package tn.isima.p05.mr3;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;
import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.List;
import java.util.Locale;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.util.ToolRunner;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

public class RatingStatsTest {
    @Rule public TemporaryFolder temporaryFolder = new TemporaryFolder();

    @Test public void classeLesBornesEtAccumuleLesClasses() {
        long[] totals = new long[5];
        RatingStats.addRating(totals, 1);
        RatingStats.addRating(totals, 2);
        RatingStats.addRating(totals, 3);
        RatingStats.addRating(totals, 4);
        RatingStats.addRating(totals, 5);
        assertEquals(5, totals[0]); assertEquals(15, totals[1]);
        assertEquals(2, totals[2]); assertEquals(1, totals[3]); assertEquals(2, totals[4]);
    }

    @Test public void parseLesNotesEtMoisValides() {
        assertEquals("5", RatingStats.parseLine("r1\tP1\t2023-12\t5.0")[3]);
        assertEquals("1", RatingStats.parseLine("r2\tP1\t2023-01\t1")[3]);
    }

    @Test public void rejetteLignesNotesEtMoisInvalides() {
        assertNull(RatingStats.parseLine(null));
        assertNull(RatingStats.parseLine("broken"));
        assertNull(RatingStats.parseLine("\tP1\t2023-01\t5.0"));
        assertNull(RatingStats.parseLine("r\t\t2023-01\t5.0"));
        assertNull(RatingStats.parseLine("r\tP1\t2023-01\t0"));
        assertNull(RatingStats.parseLine("r\tP1\t2023-01\t6"));
        assertNull(RatingStats.parseLine("r\tP1\t2023-01\t2.5"));
        assertNull(RatingStats.parseLine("r\tP1\t2023-01\tabc"));
        assertNull(RatingStats.parseLine("r\tP1\t\t5"));
        assertNull(RatingStats.parseLine("r\tP1\t2023-13\t5"));
        assertNull(RatingStats.parseLine("r\tP1\t2023-00\t5"));
    }

    @Test public void moyenneEtFormatSontDeterministes() {
        Locale old = Locale.getDefault();
        try {
            Locale.setDefault(Locale.FRANCE);
            assertEquals("P\t2023-03\t2\t5\t2.500000\t1\t1\t0",
                    RatingStats.format("P", "2023-03", 2, 5, 1, 1, 0));
        } finally { Locale.setDefault(old); }
    }

    @Test public void unePeriodeSansAvisEstAbsenteDeLaSortieMapReduce() throws Exception {
        File input = temporaryFolder.newFolder("input");
        File output = new File(temporaryFolder.getRoot(), "output");
        Files.write(new File(input, "ratings.tsv").toPath(),
                ("r1\tP\t2023-01\t4.0\n" + "r2\tP\t2023-03\t2.0\n").getBytes(StandardCharsets.UTF_8));
        Configuration conf = new Configuration();
        conf.set("mapreduce.framework.name", "local");
        conf.set("fs.defaultFS", "file:///");
        conf.setInt("mapreduce.job.reduces", 1);
        assertEquals(0, ToolRunner.run(conf, new Mr3Driver(),
                new String[] {input.getAbsolutePath(), output.getAbsolutePath()}));
        List<String> rows = Files.readAllLines(new File(output, "part-r-00000").toPath(), StandardCharsets.UTF_8);
        assertEquals(2, rows.size());
        assertTrue(rows.get(0).startsWith("P\t2023-01\t"));
        assertTrue(rows.get(1).startsWith("P\t2023-03\t"));
        assertTrue(rows.stream().noneMatch(row -> row.contains("2023-02")));
    }
}
