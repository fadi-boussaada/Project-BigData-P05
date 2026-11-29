package tn.isima.p05.mr3;

import java.io.IOException;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Reducer;

/** Associative sum, used with the same types as combiner and reducer. */
public class Mr3SumReducer extends Reducer<Text, StatsWritable, Text, Text> {
    private final Text outValue = new Text();

    @Override protected void reduce(Text key, Iterable<StatsWritable> values, Context context)
            throws IOException, InterruptedException {
        long[] totals = new long[5];
        for (StatsWritable value : values) {
            RatingStats.addTotals(totals, value.getCount(), value.getSum(), value.getLow(),
                    value.getNeutral(), value.getHigh());
        }
        String compoundKey = key.toString();
        int sep = compoundKey.indexOf('\t');
        String product = compoundKey.substring(0, sep);
        String month = compoundKey.substring(sep + 1);
        outValue.set(RatingStats.format(product, month, totals[0], totals[1], totals[2], totals[3], totals[4]));
        context.write(null, outValue);
    }
}
