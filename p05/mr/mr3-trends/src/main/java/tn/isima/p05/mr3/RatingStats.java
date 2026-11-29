package tn.isima.p05.mr3;

import java.util.Locale;
import java.util.regex.Pattern;

/** Hadoop-free parsing, classification, aggregation and rendering for MR3. */
public final class RatingStats {
    private static final Pattern MONTH = Pattern.compile("[0-9]{4}-(0[1-9]|1[0-2])");

    private RatingStats() { }

    /** Returns review key, product, month and integer rating, or null for an invalid row. */
    public static String[] parseLine(String line) {
        if (line == null) return null;
        int a = line.indexOf('\t');
        int b = a < 0 ? -1 : line.indexOf('\t', a + 1);
        int c = b < 0 ? -1 : line.indexOf('\t', b + 1);
        if (a <= 0 || b <= a + 1 || c <= b + 1 || line.indexOf('\t', c + 1) >= 0) return null;
        String reviewKey = line.substring(0, a);
        String product = line.substring(a + 1, b);
        String month = line.substring(b + 1, c);
        String ratingText = line.substring(c + 1);
        if (!MONTH.matcher(month).matches() || ratingText.isEmpty()) return null;
        try {
            double numeric = Double.parseDouble(ratingText);
            if (!Double.isFinite(numeric) || numeric < 1.0 || numeric > 5.0 || numeric != Math.rint(numeric)) return null;
            return new String[] {reviewKey, product, month, Integer.toString((int) numeric)};
        } catch (NumberFormatException ex) {
            return null;
        }
    }

    public static void addRating(long[] totals, int rating) {
        totals[0]++;
        totals[1] += rating;
        if (rating <= 2) totals[2]++;
        else if (rating == 3) totals[3]++;
        else totals[4]++;
    }

    public static long lowCount(int rating) { return rating <= 2 ? 1L : 0L; }
    public static long neutralCount(int rating) { return rating == 3 ? 1L : 0L; }
    public static long highCount(int rating) { return rating >= 4 ? 1L : 0L; }

    public static void addTotals(long[] target, long count, long sum, long low, long neutral, long high) {
        target[0] += count;
        target[1] += sum;
        target[2] += low;
        target[3] += neutral;
        target[4] += high;
    }

    public static String format(String product, String month, long count, long sum,
            long low, long neutral, long high) {
        return product + '\t' + month + '\t' + count + '\t' + sum + '\t'
                + String.format(Locale.ROOT, "%.6f", (double) sum / count)
                + '\t' + low + '\t' + neutral + '\t' + high;
    }
}
