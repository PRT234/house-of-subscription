'use client';

import { useEffect, useState } from 'react';
import { api } from '@/lib/api';

function urlBase64ToUint8Array(base64String: string) {
  const padding = '='.repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/');
  const rawData = window.atob(base64);
  const outputArray = new Uint8Array(rawData.length);
  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i);
  }
  return outputArray;
}

export function usePushNotifications() {
  const [pushSupported, setPushSupported] = useState(false);
  const [pushPermission, setPushPermission] = useState<NotificationPermission>('default');
  const [isPushSubscribed, setIsPushSubscribed] = useState(false);
  const [isPushLoading, setIsPushLoading] = useState(false);
  const [pushMessage, setPushMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  useEffect(() => {
    if (typeof window !== 'undefined' && 'serviceWorker' in navigator && 'PushManager' in window) {
      navigator.serviceWorker.ready
        .then((reg) => {
          setPushSupported(true);
          if ('Notification' in window) setPushPermission(Notification.permission);
          reg.pushManager
            .getSubscription()
            .then((sub) => setIsPushSubscribed(!!sub))
            .catch(() => {});
        })
        .catch(() => {});
    }
  }, []);

  const handleTogglePush = async () => {
    if (!pushSupported) {
      setPushMessage({ type: 'error', text: 'Browser Push Notifications are not supported in your current browser.' });
      return;
    }

    setIsPushLoading(true);
    setPushMessage(null);

    try {
      const reg = await navigator.serviceWorker.ready;

      if (isPushSubscribed) {
        const sub = await reg.pushManager.getSubscription();
        if (sub) {
          try {
            await api.delete('/api/notifications/unsubscribe', {
              body: JSON.stringify({
                endpoint: sub.endpoint,
                p256dh_key: sub.toJSON().keys?.p256dh || '',
                auth_key: sub.toJSON().keys?.auth || '',
              }),
            });
          } catch (e) {
            console.warn('Backend unsubscribe warning:', e);
          }
          await sub.unsubscribe();
        }
        setIsPushSubscribed(false);
        setPushMessage({ type: 'success', text: 'Browser push notifications have been disabled.' });
      } else {
        const perm = await Notification.requestPermission();
        setPushPermission(perm);
        if (perm !== 'granted') {
          throw new Error('Notification permission was not granted by your browser.');
        }

        const vapidRes = await api.get<{ public_key: string }>('/api/notifications/vapid-public-key');
        if (!vapidRes.public_key) {
          throw new Error('Server did not return a valid VAPID public key.');
        }

        const sub = await reg.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: urlBase64ToUint8Array(vapidRes.public_key),
        });

        const subJson = sub.toJSON();
        await api.post('/api/notifications/subscribe', {
          endpoint: sub.endpoint,
          p256dh_key: subJson.keys?.p256dh || '',
          auth_key: subJson.keys?.auth || '',
        });

        setIsPushSubscribed(true);
        setPushMessage({
          type: 'success',
          text: 'Push notifications activated! You will receive alerts 24 hours before your renewals.',
        });
      }
    } catch (err: any) {
      setPushMessage({
        type: 'error',
        text: err?.message || 'Failed to update push subscription.',
      });
    } finally {
      setIsPushLoading(false);
      setTimeout(() => setPushMessage(null), 5000);
    }
  };

  return {
    pushPermission,
    isPushSubscribed,
    isPushLoading,
    pushMessage,
    handleTogglePush,
  };
}
