package fr.directworld;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.TreeSet;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;

class TexteTest {

    /** Un texte entre guillemets qui s'adresse à quelqu'un : un accent, un guillemet français, un trou, ou deux mots. */
    private static final Pattern TEXTE = Pattern.compile("\"((?:[^\"\\\\\n]|\\\\.)*)\"");
    private static final Pattern PHRASE = Pattern.compile("[éèêàçù«]|\\{}|\\p{L}{2,} \\p{L}");
    /** Des morceaux pour la machine, pas pour quelqu'un. */
    private static final List<String> MACHINE = List.of("{}", "/ce reload pack", "craftengine reload pack", "Minecraft {}, DirectWorld {}",
            "<green>✔ <white>{}", "<gray>• {}", "<yellow>! {}", "<red>✖ {}");

    @Test
    void chaquePhraseEstTraduite() throws IOException {
        TreeSet<String> sans = new TreeSet<>();
        TreeSet<String> restent = new TreeSet<>(Texte.ANGLAIS.keySet());
        try (Stream<Path> s = Files.walk(Path.of("src/main/java"))) {
            for (Path p : s.filter(f -> f.toString().endsWith(".java")).toList()) {
                for (String l : Files.readAllLines(p)) {
                    Matcher m = TEXTE.matcher(l.strip().startsWith("*") || l.strip().startsWith("/*") ? "" : l);
                    while (m.find()) {
                        String t = m.group(1);
                        restent.remove(t);
                        if (PHRASE.matcher(t).find() && !t.contains("\\") && !MACHINE.contains(t) && !Texte.ANGLAIS.containsKey(t)) {
                            sans.add(t);
                        }
                    }
                }
            }
        }
        assertEquals(new TreeSet<String>(), sans, "pas dans anglais.json");
        assertEquals(new TreeSet<String>(), restent, "ne servent plus");
    }

    @Test
    void memesTrous() {
        Texte.ANGLAIS.forEach((fr, en) -> {
            assertEquals(fr.split("\\{}", -1).length, en.split("\\{\\d*}", -1).length, fr);
            assertFalse(en.matches(".*(directworld (exporter|poser|annuler|ajouter|retirer|donner|liste|verifier)|[éèêàç«»]).*"), en);
        });
    }

    @Test
    void valeursEtLangue() {
        Texte t = Texte.de("Plan « {} » refusé : {}.", "a$1", Texte.raison(new Texte.Refus("{} blocs, {} au plus", 5, 2)));
        assertEquals("Plan « a$1 » refusé : 5 blocs, 2 au plus.", t.en(true));
        assertEquals("Plan \"a$1\" refused: 5 blocks, 2 at most.", t.en(false));
        assertTrue(Texte.raison(new IOException("x {} y")).en(false).contains("x {} y"));
    }
}
