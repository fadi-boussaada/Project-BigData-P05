package tn.isima.p05.mr2;

import java.io.IOException;

import org.apache.hadoop.io.LongWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Mapper;

/**
 * MR2 - Mapper : lit une ligne MR1 (parent_asin TAB terme TAB tf)
 * et emet (terme, parent_asin TAB tf), pour regrouper tous les produits d'un meme terme.
 */
public class Mr2Mapper extends Mapper<LongWritable, Text, Text, Text> {

    public enum Mr2MapCounter {
        BAD_LINES      // lignes MR1 mal formees ignorees (attendu : 0)
    }

    private final Text outKey = new Text();
    private final Text outValue = new Text();

    @Override
    protected void map(LongWritable offset, Text value, Context context)
            throws IOException, InterruptedException {
        String[] f = Mr1Line.parse(value.toString());
        if (f == null) {
            context.getCounter(Mr2MapCounter.BAD_LINES).increment(1);
            return;
        }
        outKey.set(f[1]);
        outValue.set(f[0] + "\t" + f[2]);
        context.write(outKey, outValue);
    }
}
