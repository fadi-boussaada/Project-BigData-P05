package tn.isima.p05.mr3;

import java.io.DataInput;
import java.io.DataOutput;
import java.io.IOException;
import org.apache.hadoop.io.Writable;

/** Five additive counters: count, rating sum, low, neutral and high. */
public class StatsWritable implements Writable {
    private long count;
    private long sum;
    private long low;
    private long neutral;
    private long high;

    public StatsWritable() { }

    public StatsWritable(long count, long sum, long low, long neutral, long high) {
        set(count, sum, low, neutral, high);
    }

    public void set(long count, long sum, long low, long neutral, long high) {
        this.count = count; this.sum = sum; this.low = low; this.neutral = neutral; this.high = high;
    }
    public long getCount() { return count; }
    public long getSum() { return sum; }
    public long getLow() { return low; }
    public long getNeutral() { return neutral; }
    public long getHigh() { return high; }

    @Override public void write(DataOutput out) throws IOException {
        out.writeLong(count); out.writeLong(sum); out.writeLong(low); out.writeLong(neutral); out.writeLong(high);
    }
    @Override public void readFields(DataInput in) throws IOException {
        count = in.readLong(); sum = in.readLong(); low = in.readLong(); neutral = in.readLong(); high = in.readLong();
    }
}
