package tn.isima.p05.mr2;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

import org.apache.hadoop.io.NullWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Reducer;

/**
 * MR2 - Reducer : recoit un terme et tous les (parent_asin TAB tf) des produits qui le contiennent.
 *   df = nombre de ces produits (chaque couple (produit, terme) apparait une seule fois dans la sortie MR1)
 * Memoire : la liste d'un terme compte au plus N elements (N = nombre de produits), soit quelques Mo.
 * Sortie : parent_asin TAB terme TAB tf TAB df TAB tfidf
 */
public class Mr2Reducer extends Reducer<Text, Text, NullWritable, Text> {

    public enum Mr2Counter {
        TERMS,        // termes distincts traites
        PAIRS_OUT     // lignes ecrites (doit egaler le nombre de lignes de la sortie MR1)
    }

    private long n;
    private final Text out = new Text();

    @Override
    protected void setup(Context context) throws IOException, InterruptedException {
        n = context.getConfiguration().getLong("p05.mr2.N", 0L);
        if (n <= 0) {
            throw new IllegalArgumentException(
                    "Parametre -Dp05.mr2.N absent ou invalide (nombre de produits avec tokens, voir manifest du silver)");
        }
    }

    @Override
    protected void reduce(Text term, Iterable<Text> values, Context context)
            throws IOException, InterruptedException {
        List<String> items = new ArrayList<String>();
        for (Text v : values) {
            items.add(v.toString());   // copie obligatoire : Hadoop reutilise l'objet Text
        }
        long df = items.size();
        if (df > n) {
            throw new IllegalStateException("df=" + df + " > N=" + n + " pour le terme '" + term
                    + "' : N incoherent avec les donnees");
        }
        double idf = TfIdf.idf(n, df);
        String t = term.toString();
        for (String item : items) {
            int tab = item.indexOf('\t');
            String parentAsin = item.substring(0, tab);
            int tf = Integer.parseInt(item.substring(tab + 1));
            String score = TfIdf.format(TfIdf.tfWeight(tf) * idf);
            out.set(parentAsin + "\t" + t + "\t" + tf + "\t" + df + "\t" + score);
            context.write(NullWritable.get(), out);
        }
        context.getCounter(Mr2Counter.TERMS).increment(1);
        context.getCounter(Mr2Counter.PAIRS_OUT).increment(df);
    }
}
