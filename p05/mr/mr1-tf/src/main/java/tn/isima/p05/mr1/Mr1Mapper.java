package tn.isima.p05.mr1;

import java.io.IOException;
import java.util.StringTokenizer;

import org.apache.hadoop.io.IntWritable;
import org.apache.hadoop.io.LongWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Mapper;

/**
 * MR1 - Mapper : pour chaque token d'un avis, emet ((parent_asin TAB token), 1).
 */
public class Mr1Mapper extends Mapper<LongWritable, Text, Text, IntWritable> {

    /** Compteurs visibles dans la sortie du job (groupe = nom de l'enum). */
    public enum Mr1Counter {
        BAD_LINES,        // lignes mal formees ignorees (attendu : 0)
        TOKENS_EMITTED    // total de tokens emis (doit egaler tokens_total du manifest)
    }

    private static final IntWritable ONE = new IntWritable(1);
    private final Text outKey = new Text();   // objets reutilises : pas d'allocation par token

    @Override
    protected void map(LongWritable offset, Text value, Context context)
            throws IOException, InterruptedException {
        String[] parts = TokenLine.split(value.toString());
        if (parts == null) {
            context.getCounter(Mr1Counter.BAD_LINES).increment(1);
            return;
        }
        String prefix = parts[0] + "\t";
        StringTokenizer st = new StringTokenizer(parts[1], " ");
        long emitted = 0;
        while (st.hasMoreTokens()) {
            outKey.set(prefix + st.nextToken());
            context.write(outKey, ONE);
            emitted++;
        }
        context.getCounter(Mr1Counter.TOKENS_EMITTED).increment(emitted);
    }
}
