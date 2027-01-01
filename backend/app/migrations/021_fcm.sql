-- Notifiche immediate nell'app Android (#101): l'indirizzo del telefono in Firebase Cloud Messaging.
ALTER TABLE app_devices ADD COLUMN fcm_token TEXT NOT NULL DEFAULT '';
