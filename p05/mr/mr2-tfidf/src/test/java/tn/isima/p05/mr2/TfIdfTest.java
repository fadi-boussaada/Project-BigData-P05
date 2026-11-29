package tn.isima.p05.mr2;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

import java.util.Locale;

import org.junit.Test;

public class TfIdfTest {

    @Test
    public void idfNulQuandLeTermeEstDansTousLesProduits() {
        assertEquals(0.0, TfIdf.idf(3, 3), 0.0);
    }

    @Test
    public void idfValeursDeL0() {
        assertEquals(Math.log(4.0 / 3.0), TfIdf.idf(3, 2), 1e-12);   // ~0.2877
        assertEquals(Math.log(2.0), TfIdf.idf(3, 1), 1e-12);         // ~0.6931
    }

    @Test
    public void poidsTf() {
        assertEquals(1.0, TfIdf.tfWeight(1), 0.0);
        assertEquals(1.0 + Math.log(3), TfIdf.tfWeight(3), 1e-12);
    }

    @Test
    public void exemplesDeL0() {
        assertEquals("0.603733", TfIdf.format(TfIdf.score(3, 3, 2)));   // TOY_A / quiet
        assertEquals("1.454647", TfIdf.format(TfIdf.score(3, 3, 1)));   // TOY_A / reliable
        assertEquals("0.000000", TfIdf.format(TfIdf.score(1, 3, 3)));   // delivery : df = N
    }

    @Test
    public void idfJamaisNegatifQuandDfInferieurOuEgalN() {
        for (long df = 1; df <= 50; df++) {
            assertTrue(TfIdf.idf(50, df) >= 0.0);
        }
    }

    @Test
    public void formatIndependantDuLocale() {
        Locale old = Locale.getDefault();
        try {
            Locale.setDefault(Locale.FRANCE);
            assertEquals("0.287682", TfIdf.format(TfIdf.idf(3, 2)));
        } finally {
            Locale.setDefault(old);
        }
    }

    @Test
    public void ligneMr1Valide() {
        assertArrayEquals(new String[] {"P1", "quiet", "3"}, Mr1Line.parse("P1\tquiet\t3"));
    }

    @Test
    public void ligneMr1Invalide() {
        assertNull(Mr1Line.parse(null));
        assertNull(Mr1Line.parse(""));
        assertNull(Mr1Line.parse("P1\tquiet"));
        assertNull(Mr1Line.parse("P1\tquiet\t"));
        assertNull(Mr1Line.parse("P1\t\t3"));
        assertNull(Mr1Line.parse("\tquiet\t3"));
        assertNull(Mr1Line.parse("P1\tquiet\t0"));
        assertNull(Mr1Line.parse("P1\tquiet\t-2"));
        assertNull(Mr1Line.parse("P1\tquiet\tabc"));
        assertNull(Mr1Line.parse("P1\tquiet\t3\textra"));
        assertNull(Mr1Line.parse("P1\tquiet\t99999999999"));
    }
}
