package io.github.tehmaat.galacticfeed;

import android.util.Log;
import com.google.firebase.messaging.FirebaseMessagingService;
import com.google.firebase.messaging.RemoteMessage;

/** Il segnale di Firebase (#101): non dice niente, fa partire subito il controllo delle notifiche. */
public class WakeService extends FirebaseMessagingService {

    @Override
    public void onMessageReceived(RemoteMessage message) {
        check();
    }

    /** L'indirizzo del telefono è cambiato: il controllo lo manda al server. */
    @Override
    public void onNewToken(String token) {
        check();
    }

    private void check() {
        try {
            PushCheck.run(getApplicationContext());
        } catch (Exception e) {
            Log.i("GalacticFeed", "Controllo delle notifiche non riuscito: " + e);
        }
    }
}
