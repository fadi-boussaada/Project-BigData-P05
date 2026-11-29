package tn.isima.p05.mr3;

import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.conf.Configured;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;
import org.apache.hadoop.mapreduce.lib.output.FileOutputFormat;
import org.apache.hadoop.util.Tool;
import org.apache.hadoop.util.ToolRunner;

/** Usage: hadoop jar ... tn.isima.p05.mr3.Mr3Driver <input> <output>. */
public class Mr3Driver extends Configured implements Tool {
    @Override public int run(String[] args) throws Exception {
        if (args.length != 2) {
            System.err.println("Usage : Mr3Driver <entree> <sortie>");
            return 2;
        }
        Configuration conf = getConf();
        boolean useCombiner = conf.getBoolean("p05.mr3.combiner", true);
        Job job = Job.getInstance(conf, "p05-mr3-monthly-ratings" + (useCombiner ? "" : "-sans-combiner"));
        job.setJarByClass(Mr3Driver.class);
        job.setMapperClass(Mr3Mapper.class);
        if (useCombiner) job.setCombinerClass(Mr3Combiner.class);
        job.setReducerClass(Mr3SumReducer.class);
        job.setMapOutputKeyClass(Text.class);
        job.setMapOutputValueClass(StatsWritable.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(Text.class);
        if (conf.get("mapreduce.job.reduces") == null) job.setNumReduceTasks(1);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        FileOutputFormat.setOutputPath(job, new Path(args[1]));
        return job.waitForCompletion(true) ? 0 : 1;
    }

    public static void main(String[] args) throws Exception {
        System.exit(ToolRunner.run(new Configuration(), new Mr3Driver(), args));
    }
}
