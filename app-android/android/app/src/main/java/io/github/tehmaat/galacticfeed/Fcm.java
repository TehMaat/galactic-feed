package io.github.tehmaat.galacticfeed;

import android.content.Context;
import android.util.Log;
import com.google.android.gms.tasks.Tasks;
import com.google.firebase.FirebaseApp;
import com.google.firebase.FirebaseOptions;
import com.google.firebase.messaging.FirebaseMessaging;
import java.util.concurrent.TimeUnit;
import org.json.JSONObject;

/**
 * Notifiche immediate (#101). Il progetto Firebase è del server, non dell'APK: i suoi dati pubblici arrivano
 * con il controllo delle notifiche, e se l'amministratore le spegne spariscono allo stesso modo.
 * Il segnale di Firebase è vuoto: sveglia il telefono, che fa subito il solito controllo.
 */
final class Fcm {

    private static final String TAG = "GalacticFeed";

    private Fcm() {}

    /** All'avvio del processo, anche quando lo fa partire un segnale con l'app chiusa. */
    static synchronized void start(Context context) {
        String config = PushStore.fcmConfig(context);
        if (config == null || !FirebaseApp.getApps(context).isEmpty()) return;
        try {
            init(context, new JSONObject(config));
        } catch (Exception e) {
            Log.i(TAG, "Firebase non parte: " + e);
        }
    }

    /**
     * Adegua il telefono a quello che dice il server (null: spente). Va chiamato fuori dal thread principale.
     * Restituisce true se il telefono ha un indirizzo nuovo da mandare al server.
     */
    static boolean apply(Context context, JSONObject config) {
        if (config == null) {
            if (PushStore.fcmConfig(context) != null) stop(context);
            return false;
        }
        String wanted = config.toString();
        try {
            synchronized (Fcm.class) {
                // Spente mentre il controllo era in corso.
                if (!PushStore.on(context)) return false;
                if (!wanted.equals(PushStore.fcmConfig(context)) || FirebaseApp.getApps(context).isEmpty()) {
                    stop(context);
                    init(context, config);
                    PushStore.fcm(context, wanted, null);
                }
            }
            // L'attesa è fuori dal blocco: chi spegne le notifiche non deve aspettare Google.
            String token = Tasks.await(FirebaseMessaging.getInstance().getToken(), 20, TimeUnit.SECONDS);
            synchronized (Fcm.class) {
                if (token == null || !wanted.equals(PushStore.fcmConfig(context)) || token.equals(PushStore.fcmToken(context))) return false;
                PushStore.fcm(context, wanted, token);
                return true;
            }
        } catch (Exception e) {
            // Senza Google Play Services, o senza rete: resta il controllo ogni 15 minuti.
            Log.i(TAG, "Notifiche immediate non disponibili: " + e);
            return false;
        }
    }

    static synchronized void stop(Context context) {
        PushStore.fcm(context, null, null);
        try {
            for (FirebaseApp app : FirebaseApp.getApps(context)) {
                // L'indirizzo si cancella anche da Google, se la rete c'è; il progetto si toglie comunque.
                try {
                    FirebaseMessaging.getInstance().deleteToken();
                } finally {
                    app.delete();
                }
            }
        } catch (Exception e) {
            Log.i(TAG, "Firebase non si ferma: " + e);
        }
    }

    private static void init(Context context, JSONObject config) throws Exception {
        FirebaseApp.initializeApp(
            context,
            new FirebaseOptions.Builder()
                .setProjectId(config.getString("project_id"))
                .setGcmSenderId(config.getString("sender_id"))
                .setApplicationId(config.getString("app_id"))
                .setApiKey(config.getString("api_key"))
                .build()
        );
    }
}
