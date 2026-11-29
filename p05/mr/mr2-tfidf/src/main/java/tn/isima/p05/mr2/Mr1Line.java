package tn.isima.p05.mr2;

/**
 * Lecture d'une ligne de sortie MR1 :  parent_asin TAB terme TAB tf_raw
 * Classe sans dependance Hadoop (testable seule).
 */
public final class Mr1Line {

    private Mr1Line() {
    }

    /**
     * Retourne {parent_asin, terme, tf} ou null si la ligne est mal formee
     * (pas exactement 3 champs, champ vide, tf non entier strictement positif).
     */
    public static String[] parse(String line) {
        if (line == null) {
            return null;
        }
        int t1 = line.indexOf('\t');
        if (t1 <= 0) {
            return null;
        }
        int t2 = line.indexOf('\t', t1 + 1);
        if (t2 < 0 || t2 == t1 + 1 || line.indexOf('\t', t2 + 1) >= 0) {
            return null;
        }
        String tf = line.substring(t2 + 1);
        if (tf.isEmpty()) {
            return null;
        }
        for (int i = 0; i < tf.length(); i++) {
            char c = tf.charAt(i);
            if (c < '0' || c > '9') {
                return null;
            }
        }
        try {
            if (Integer.parseInt(tf) <= 0) {
                return null;
            }
        } catch (NumberFormatException e) {
            return null;
        }
        return new String[] {line.substring(0, t1), line.substring(t1 + 1, t2), tf};
    }
}
