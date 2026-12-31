package io.github.tehmaat.galacticfeed;

import android.content.Context;
import android.content.SharedPreferences;

/** L'iscrizione di questo telefono alle notifiche: server, token e ultima notifica ritirata. */
final class PushStore {

    private static final String PREFS = "galactic-feed-push";

    private PushStore() {}

    private static SharedPreferences prefs(Context context) {
        return context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    static void save(Context context, String server, int device, String token) {
        prefs(context).edit().clear().putString("server", server).putInt("device", device).putString("token", token).commit();
    }

    static void clear(Context context) {
        prefs(context).edit().clear().commit();
    }

    static boolean on(Context context) {
        return token(context) != null && server(context) != null;
    }

    static String server(Context context) {
        return prefs(context).getString("server", null);
    }

    static String token(Context context) {
        return prefs(context).getString("token", null);
    }

    static int device(Context context) {
        return prefs(context).getInt("device", 0);
    }

    static long last(Context context) {
        return prefs(context).getLong("last", 0);
    }

    /** I dati del progetto Firebase del server (#101), o null se le notifiche immediate sono spente. */
    static String fcmConfig(Context context) {
        return prefs(context).getString("fcm", null);
    }

    /** L'indirizzo del telefono in Firebase. */
    static String fcmToken(Context context) {
        return prefs(context).getString("fcm-token", null);
    }

    static void fcm(Context context, String config, String token) {
        prefs(context).edit().putString("fcm", config).putString("fcm-token", token).commit();
    }

    static void last(Context context, long id) {
        prefs(context).edit().putLong("last", id).commit();
    }
}
