package io.github.tehmaat.galacticfeed;

import android.content.Context;
import android.content.SharedPreferences;

/** L'indirizzo del server scelto dall'utente, salvato sul telefono. */
final class ServerStore {

    private static final String PREFS = "galactic-feed";
    private static final String KEY = "server";
    private static final String LAST = "last-server";

    private ServerStore() {}

    private static SharedPreferences prefs(Context context) {
        return context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    static String get(Context context) {
        return prefs(context).getString(KEY, null);
    }

    /** L'ultimo server usato, per riproporlo quando si cambia server. */
    static String last(Context context) {
        return prefs(context).getString(LAST, null);
    }

    static void save(Context context, String url) {
        prefs(context).edit().putString(KEY, url).putString(LAST, url).commit();
    }

    static void clear(Context context) {
        prefs(context).edit().remove(KEY).commit();
    }
}
