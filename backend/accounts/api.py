from ninja import Router, Status
from django.db import IntegrityError
from accounts.models import User
from accounts.schemas import SignupRequest, LoginRequest, GoogleAuthRequest, AuthResponse, UserOut
from accounts.services import create_access_token, verify_google_token
from accounts.authentication import JWTAuth
from subscriptions.models import UserSettings
from subscriptions.services import check_rate_limit

router = Router(tags=['Auth'])


def _client_ip(request) -> str:
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', 'unknown')


def _format_user_out(user: User) -> UserOut:
    return UserOut.model_validate(user)


@router.post('/signup', response={200: AuthResponse, 400: dict, 409: dict, 429: dict})
def signup(request, data: SignupRequest):
    check_rate_limit('auth:signup', _client_ip(request), limit=20, window_seconds=300)
    email = data.email.strip().lower()
    if len(data.password) < 8:
        return Status(400, {'detail': 'Password must be at least 8 characters'})
    if User.objects.filter(email=email).exists():
        return Status(409, {'detail': 'Email already registered'})
    try:
        user = User.objects.create_user(
            username=email,
            email=email,
            password=data.password,
            display_name=data.display_name.strip() or email.split('@')[0],
        )
        UserSettings.objects.get_or_create(user=user)
        token = create_access_token(str(user.id), user.email)
        return Status(200, {
            'access_token': token,
            'token_type': 'bearer',
            'user': _format_user_out(user),
        })
    except IntegrityError:
        return Status(409, {'detail': 'User creation conflict'})


@router.post('/login', response={200: AuthResponse, 401: dict, 429: dict})
def login(request, data: LoginRequest):
    email = data.email.strip().lower()
    check_rate_limit('auth:login', f'{_client_ip(request)}:{email}', limit=15, window_seconds=300)
    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        return Status(401, {'detail': 'Invalid credentials'})
    if not user.is_active or not user.check_password(data.password):
        return Status(401, {'detail': 'Invalid credentials'})
    token = create_access_token(str(user.id), user.email)
    return Status(200, {
        'access_token': token,
        'token_type': 'bearer',
        'user': _format_user_out(user),
    })


@router.post('/google', response={200: AuthResponse, 401: dict, 429: dict})
def google_auth(request, data: GoogleAuthRequest):
    check_rate_limit('auth:google', _client_ip(request), limit=20, window_seconds=300)
    try:
        google_info = verify_google_token(data.id_token)
    except ValueError as e:
        return Status(401, {'detail': str(e)})
    email = google_info['email'].strip().lower()
    user, created = User.objects.get_or_create(
        email=email,
        defaults={
            'username': email,
            'display_name': google_info.get('name') or email.split('@')[0],
            'avatar_url': google_info.get('picture', ''),
            'auth_provider': 'google',
        },
    )
    if not user.is_active:
        return Status(401, {'detail': 'Invalid credentials'})
    if created:
        user.set_unusable_password()
        user.save()
        UserSettings.objects.get_or_create(user=user)
    token = create_access_token(str(user.id), user.email)
    return Status(200, {
        'access_token': token,
        'token_type': 'bearer',
        'user': _format_user_out(user),
    })


@router.get('/me', response=UserOut, auth=JWTAuth())
def me(request):
    return request.auth


@router.delete('/delete-account', response={200: dict, 401: dict}, auth=JWTAuth())
def delete_account(request):
    user = request.auth
    if user:
        user.delete()
        return Status(200, {'deleted': True})
    return Status(401, {'detail': 'Invalid user'})
