package tn.isima.p05.mr1;

import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.conf.Configured;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.IntWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;
import org.apache.hadoop.mapreduce.lib.output.FileOutputFormat;
import org.apache.hadoop.util.Tool;
import org.apache.hadoop.util.ToolRunner;

/**
 * MR1 - Driver.
 *
 * Usage : hadoop jar p05-mr1-0.1.jar tn.isima.p05.mr1.Mr1Driver [-D options] <entree> <sortie>
 *
 * Options utiles :
 *   -Dp05.mr1.combiner=false   desactive le Combiner (pour comparer les performances)
 *   -Dmapreduce.job.reduces=N  nombre de reducers (defaut ici : 1)
 *
 * Le repertoire de sortie ne doit pas exister (Hadoop refuse d'ecraser).
 */
public class Mr1Driver extends Configured implements Tool {

    @Override
    public int run(String[] args) throws Exception {
        if (args.length != 2) {
            System.err.println("Usage : Mr1Driver [-D options] <entree> <sortie>");
            return 2;
        }
        Configuration conf = getConf();
        boolean useCombiner = conf.getBoolean("p05.mr1.combiner", true);

        Job job = Job.getInstance(conf, "p05-mr1-tf" + (useCombiner ? "" : "-sans-combiner"));
        job.setJarByClass(Mr1Driver.class);

        job.setMapperClass(Mr1Mapper.class);
        if (useCombiner) {
            job.setCombinerClass(Mr1SumReducer.class);
        }
        job.setReducerClass(Mr1SumReducer.class);

        job.setMapOutputKeyClass(Text.class);
        job.setMapOutputValueClass(IntWritable.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(IntWritable.class);

        if (conf.get("mapreduce.job.reduces") == null) {
            job.setNumReduceTasks(1);
        }

        FileInputFormat.addInputPath(job, new Path(args[0]));
        FileOutputFormat.setOutputPath(job, new Path(args[1]));

        return job.waitForCompletion(true) ? 0 : 1;
    }

    public static void main(String[] args) throws Exception {
        System.exit(ToolRunner.run(new Configuration(), new Mr1Driver(), args));
    }
}
