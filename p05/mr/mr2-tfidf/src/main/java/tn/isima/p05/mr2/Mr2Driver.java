package tn.isima.p05.mr2;

import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.conf.Configured;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.NullWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;
import org.apache.hadoop.mapreduce.lib.output.FileOutputFormat;
import org.apache.hadoop.util.Tool;
import org.apache.hadoop.util.ToolRunner;

/**
 * MR2 - Driver (un seul job, cle = terme).
 *
 * Usage : hadoop jar p05-mr2-0.1.jar tn.isima.p05.mr2.Mr2Driver -Dp05.mr2.N=<N> [-D options] <entree MR1> <sortie>
 *
 *   -Dp05.mr2.N=<N>            obligatoire : nombre de produits avec tokens (N_products_with_tokens du manifest)
 *   -Dmapreduce.job.reduces=K  nombre de reducers (defaut ici : 1)
 *
 * Pas de Combiner : il n'y a rien a pre-agreger avant le calcul de df.
 */
public class Mr2Driver extends Configured implements Tool {

    @Override
    public int run(String[] args) throws Exception {
        if (args.length != 2) {
            System.err.println("Usage : Mr2Driver -Dp05.mr2.N=<N> [-D options] <entree MR1> <sortie>");
            return 2;
        }
        Configuration conf = getConf();
        if (conf.getLong("p05.mr2.N", 0L) <= 0) {
            System.err.println("Erreur : -Dp05.mr2.N=<N> est obligatoire (N > 0).");
            return 2;
        }

        Job job = Job.getInstance(conf, "p05-mr2-tfidf");
        job.setJarByClass(Mr2Driver.class);

        job.setMapperClass(Mr2Mapper.class);
        job.setReducerClass(Mr2Reducer.class);

        job.setMapOutputKeyClass(Text.class);
        job.setMapOutputValueClass(Text.class);
        job.setOutputKeyClass(NullWritable.class);
        job.setOutputValueClass(Text.class);

        if (conf.get("mapreduce.job.reduces") == null) {
            job.setNumReduceTasks(1);
        }

        FileInputFormat.addInputPath(job, new Path(args[0]));
        FileOutputFormat.setOutputPath(job, new Path(args[1]));

        return job.waitForCompletion(true) ? 0 : 1;
    }

    public static void main(String[] args) throws Exception {
        System.exit(ToolRunner.run(new Configuration(), new Mr2Driver(), args));
    }
}
