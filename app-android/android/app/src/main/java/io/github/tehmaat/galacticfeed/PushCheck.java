package io.github.tehmaat.galacticfeed;

import android.Manifest;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.job.JobInfo;
import android.app.job.JobScheduler;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Build;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * Le notifiche dell'app (#99). Nella WebView il Web Push non esiste: il telefono chiede da solo al
 * server le sue notifiche ogni 15 minuti, il minimo che Android permette a un lavoro periodico.
 * Se il server ha Firebase (#101) un segnale fa partire lo stesso controllo subito.
 */
final class PushCheck {

    static final String NEWS = "notizie";
    static final String EDITION = "edizione";
    /** Dove apre la notifica: un percorso del server, come «/?a=12». */
    static final String EXTRA_PATH = "galacticfeed.path";

    private static final int JOB = 99;
    private static final long EVERY = 15 * 60 * 1000L;
    private static final int TIMEOUT = 20_000;

    private PushCheck() {}

    static void schedule(Context context) {
        JobScheduler jobs = (JobScheduler) context.getSystemService(Context.JOB_SCHEDULER_SERVICE);
        jobs.schedule(
            new JobInfo.Builder(JOB, new ComponentName(context, PushJob.class))
                .setPeriodic(EVERY)
                .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
                .setPersisted(true)
                .build()
        );
    }

    /** Spegne le notifiche: niente più controlli, e il token si dimentica. */
    static void stop(Context context) {
        ((JobScheduler) context.getSystemService(Context.JOB_SCHEDULER_SERVICE)).cancel(JOB);
        Fcm.stop(context);
        PushStore.clear(context);
        manager(context).cancelAll();
    }

    /** Android 13 e successivi chiedono il permesso; su tutti l'utente può spegnerle dalle impostazioni. */
    static boolean allowed(Context context) {
        boolean granted =
            Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU ||
            context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED;
        return granted && manager(context).areNotificationsEnabled();
    }

    static NotificationManager manager(Context context) {
        return (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
    }

    /** I canali: nelle impostazioni di Android ognuno ha il suo suono e si spegne a parte. */
    static void channels(Context context) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return;
        NotificationManager manager = manager(context);
        manager.createNotificationChannel(
            new NotificationChannel(NEWS, context.getString(R.string.channel_news), NotificationManager.IMPORTANCE_DEFAULT)
        );
        manager.createNotificationChannel(
            new NotificationChannel(EDITION, context.getString(R.string.channel_edition), NotificationManager.IMPORTANCE_DEFAULT)
        );
    }

    /** Un controllo, fuori dal thread principale. Un controllo alla volta, così nessuna notifica esce due volte. */
    static synchronized void run(Context context) throws IOException, JSONException {
        // Un indirizzo Firebase nuovo si manda subito, senza aspettare il prossimo giro.
        if (request(context)) request(context);
    }

    /** Restituisce true se il telefono ha un indirizzo Firebase che il server non conosce ancora. */
    private static boolean request(Context context) throws IOException, JSONException {
        String server = PushStore.server(context);
        String token = PushStore.token(context);
        if (server == null || token == null || !allowed(context)) return false;
        HttpURLConnection http = (HttpURLConnection) new URL(server + "/api/push/app/check").openConnection();
        try {
            http.setConnectTimeout(TIMEOUT);
            http.setReadTimeout(TIMEOUT);
            // Un redirect porterebbe il token a un altro indirizzo.
            http.setInstanceFollowRedirects(false);
            http.setRequestMethod("POST");
            http.setDoOutput(true);
            http.setRequestProperty("Content-Type", "application/json");
            http.setRequestProperty("Accept", "application/json");
            http.setRequestProperty("Authorization", "Bearer " + token);
            http.setRequestProperty("User-Agent", "GalacticFeedAndroid/" + BuildConfig.VERSION_NAME);
            String address = PushStore.fcmToken(context);
            JSONObject ask = new JSONObject().put("after", PushStore.last(context)).put("fcm", address == null ? "" : address);
            byte[] body = ask.toString().getBytes(StandardCharsets.UTF_8);
            try (OutputStream out = http.getOutputStream()) {
                out.write(body);
            }
            int status = http.getResponseCode();
            // 401 con la risposta del server: spente da un'altra parte, o utente tolto. Un 401 di un reverse
            // proxy invece non è JSON, e non deve spegnere niente.
            if (status == HttpURLConnection.HTTP_UNAUTHORIZED && String.valueOf(http.getContentType()).startsWith("application/json")) {
                if (token.equals(PushStore.token(context))) stop(context);
                return false;
            }
            if (status != HttpURLConnection.HTTP_OK) throw new IOException("HTTP " + status);
            JSONObject data = new JSONObject(read(http.getInputStream()));
            // Nel frattempo le notifiche possono essere state spente, o riaccese con un altro token.
            if (!token.equals(PushStore.token(context))) return false;
            JSONArray list = data.getJSONArray("notifications");
            for (int i = 0; i < list.length(); i++) show(context, list.getJSONObject(i), data.optInt("badge"));
            PushStore.last(context, data.getLong("last"));
            return Fcm.apply(context, data.optJSONObject("fcm"));
        } finally {
            http.disconnect();
        }
    }

    private static void show(Context context, JSONObject n, int badge) {
        channels(context);
        String tag = n.optString("tag");
        Intent open = new Intent(context, MainActivity.class)
            .setAction(Intent.ACTION_VIEW)
            .putExtra(EXTRA_PATH, n.optString("url", "/"))
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent tap = PendingIntent.getActivity(
            context,
            tag.hashCode(),
            open,
            PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );
        String text = n.optString("body");
        Notification.Builder builder = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
            ? new Notification.Builder(context, EDITION.equals(n.optString("channel")) ? EDITION : NEWS)
            : new Notification.Builder(context);
        Notification notification = builder
            .setSmallIcon(R.drawable.ic_notification)
            .setColor(0xFF0F766E)
            .setContentTitle(n.optString("title"))
            .setContentText(text.replace('\n', ' '))
            .setStyle(new Notification.BigTextStyle().bigText(text))
            .setNumber(badge)
            .setAutoCancel(true)
            .setContentIntent(tap)
            .build();
        manager(context).notify(tag, 1, notification);
    }

    private static String read(InputStream in) throws IOException {
        try (InputStream source = in; ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            byte[] buf = new byte[8192];
            int n;
            while ((n = source.read(buf)) > 0) {
                out.write(buf, 0, n);
                if (out.size() > 1_000_000) throw new IOException("Risposta troppo grande");
            }
            return new String(out.toByteArray(), StandardCharsets.UTF_8);
        }
    }
}
