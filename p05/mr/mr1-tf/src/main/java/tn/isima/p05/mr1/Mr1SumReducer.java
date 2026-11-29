package tn.isima.p05.mr1;

import java.io.IOException;

import org.apache.hadoop.io.IntWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Reducer;

/**
 * Somme des valeurs d'une cle (parent_asin TAB token).
 * Utilisee comme Combiner ET comme Reducer : l'addition est associative et commutative,
 * et les types d'entree et de sortie sont identiques (exigence du Combiner).
 * Sortie texte : parent_asin TAB token TAB tf_raw
 */
public class Mr1SumReducer extends Reducer<Text, IntWritable, Text, IntWritable> {

    private final IntWritable result = new IntWritable();

    @Override
    protected void reduce(Text key, Iterable<IntWritable> values, Context context)
            throws IOException, InterruptedException {
        long sum = 0;
        for (IntWritable v : values) {
            sum += v.get();
        }
        result.set(Math.toIntExact(sum));   // leve une exception si debordement (jamais attendu ici)
        context.write(key, result);
    }
}
