package tn.isima.p05.mr3;

import java.io.IOException;
import org.apache.hadoop.io.LongWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Mapper;

public class Mr3Mapper extends Mapper<LongWritable, Text, Text, StatsWritable> {
    public enum Mr3Counter { BAD_RECORDS }
    private final Text outKey = new Text();
    private final StatsWritable outValue = new StatsWritable();

    @Override protected void map(LongWritable offset, Text value, Context context)
            throws IOException, InterruptedException {
        String[] fields = RatingStats.parseLine(value.toString());
        if (fields == null) {
            context.getCounter(Mr3Counter.BAD_RECORDS).increment(1);
            return;
        }
        int rating = Integer.parseInt(fields[3]);
        outKey.set(fields[1] + '\t' + fields[2]);
        outValue.set(1, rating, RatingStats.lowCount(rating),
                RatingStats.neutralCount(rating), RatingStats.highCount(rating));
        context.write(outKey, outValue);
    }
}
