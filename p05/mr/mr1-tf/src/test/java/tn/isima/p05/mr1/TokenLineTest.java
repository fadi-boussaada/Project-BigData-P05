package tn.isima.p05.mr1;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertNull;

import org.junit.Test;

public class TokenLineTest {

    @Test
    public void ligneValide() {
        assertArrayEquals(new String[] {"P1", "good quiet not noisy"},
                TokenLine.split("abc123\tP1\tgood quiet not noisy"));
    }

    @Test
    public void moinsDeTroisChamps() {
        assertNull(TokenLine.split("abc123\tP1"));
        assertNull(TokenLine.split("abc123"));
        assertNull(TokenLine.split(""));
    }

    @Test
    public void parentAsinVide() {
        assertNull(TokenLine.split("abc123\t\tgood quiet"));
    }

    @Test
    public void tokensVides() {
        assertNull(TokenLine.split("abc123\tP1\t"));
        assertNull(TokenLine.split("abc123\tP1\t   "));
    }

    @Test
    public void nullEstRejete() {
        assertNull(TokenLine.split(null));
    }
}
