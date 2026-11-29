package tn.isima.p05.mr3;

import java.io.IOException;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Reducer;

/** Adds partial counters and rating sums; it never combines averages. */
public class Mr3Combiner extends Reducer<Text, StatsWritable, Text, StatsWritable> {
    private final StatsWritable result = new StatsWritable();

    @Override protected void reduce(Text key, Iterable<StatsWritable> values, Context context)
            throws IOException, InterruptedException {
        long[] totals = new long[5];
        for (StatsWritable value : values) {
            RatingStats.addTotals(totals, value.getCount(), value.getSum(), value.getLow(),
                    value.getNeutral(), value.getHigh());
        }
        result.set(totals[0], totals[1], totals[2], totals[3], totals[4]);
        context.write(key, result);
    }
}
