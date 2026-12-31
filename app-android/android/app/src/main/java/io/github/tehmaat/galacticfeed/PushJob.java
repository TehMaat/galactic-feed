package io.github.tehmaat.galacticfeed;

import android.app.job.JobParameters;
import android.app.job.JobService;
import android.util.Log;

/** Il controllo periodico delle notifiche (#99): lo fa partire Android, anche con l'app chiusa e dopo un riavvio. */
public class PushJob extends JobService {

    @Override
    public boolean onStartJob(JobParameters params) {
        new Thread(() -> {
            try {
                PushCheck.run(getApplicationContext());
            } catch (Exception e) {
                // Senza rete o con il server spento: ci riprova il giro dopo.
                Log.i("GalacticFeed", "Controllo delle notifiche non riuscito: " + e);
            }
            jobFinished(params, false);
        }).start();
        return true;
    }

    @Override
    public boolean onStopJob(JobParameters params) {
        return false;
    }
}
