package tn.isima.p05.mr2;

import java.util.Locale;

/**
 * Formules TF-IDF du projet (note de cadrage) :
 *   poids_tf = 1 + ln(tf)
 *   idf      = ln((N + 1) / (df + 1))      N = nombre de produits ayant au moins un token
 *   tfidf    = poids_tf * idf
 * Avec df <= N, idf >= 0 ; idf = 0 exactement quand le terme est present dans tous les produits.
 */
public final class TfIdf {

    private TfIdf() {
    }

    public static double tfWeight(int tf) {
        return 1.0 + Math.log(tf);
    }

    public static double idf(long n, long df) {
        return Math.log((n + 1.0) / (df + 1.0));
    }

    public static double score(int tf, long n, long df) {
        return tfWeight(tf) * idf(n, df);
    }

    /** 6 decimales, point decimal quel que soit le Locale de la machine. */
    public static String format(double value) {
        return String.format(Locale.ROOT, "%.6f", value);
    }
}
