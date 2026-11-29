package tn.isima.p05.mr1;

/**
 * Lecture d'une ligne de tokens.tsv :  review_key TAB parent_asin TAB tok1 tok2 tok3 ...
 * Classe sans dependance Hadoop (testable seule).
 */
public final class TokenLine {

    private TokenLine() {
    }

    /**
     * Retourne {parent_asin, champ_tokens}, ou null si la ligne est mal formee
     * (moins de 3 champs, parent_asin vide ou champ de tokens vide).
     */
    public static String[] split(String line) {
        if (line == null) {
            return null;
        }
        int t1 = line.indexOf('\t');
        if (t1 < 0) {
            return null;
        }
        int t2 = line.indexOf('\t', t1 + 1);
        if (t2 < 0) {
            return null;
        }
        String parentAsin = line.substring(t1 + 1, t2);
        String tokens = line.substring(t2 + 1);
        if (parentAsin.isEmpty() || tokens.trim().isEmpty()) {
            return null;
        }
        return new String[] {parentAsin, tokens};
    }
}
