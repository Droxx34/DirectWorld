package fr.directworld;

import com.google.gson.Gson;
import com.google.gson.reflect.TypeToken;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;

/**
 * Une phrase, traduite au moment de la dire. Le code l'écrit en français, « {} » pour chaque valeur ; anglais.json donne
 * l'anglais (« {2} » : la deuxième valeur). Une valeur peut être elle-même un Texte.
 */
public record Texte(String modele, Object... valeurs) {

    public static final Texte VIDE = new Texte("");
    private static final Pattern TROU = Pattern.compile("\\{(\\d*)}");
    static final Map<String, String> ANGLAIS = lire();

    private static Map<String, String> lire() {
        try (InputStream s = Texte.class.getResourceAsStream("/anglais.json")) {
            return new Gson().fromJson(new InputStreamReader(s, StandardCharsets.UTF_8), new TypeToken<Map<String, String>>() { }.getType());
        } catch (IOException ex) {
            throw new IllegalStateException(ex);
        }
    }

    public static Texte de(String modele, Object... valeurs) {
        return new Texte(modele, valeurs);
    }

    /** Un joueur dont le jeu est en français, ou la console d'une machine en français. Tous les autres : anglais. */
    public static boolean francais(CommandSender qui) {
        return (qui instanceof Player j ? j.locale() : Locale.getDefault()).getLanguage().equals("fr");
    }

    public String en(boolean francais) {
        Matcher m = TROU.matcher(francais ? modele : ANGLAIS.getOrDefault(modele, modele));
        StringBuilder s = new StringBuilder();
        for (int i = 0; m.find(); i++) {
            Object v = valeurs[m.group(1).isEmpty() ? i : Integer.parseInt(m.group(1)) - 1];
            m.appendReplacement(s, Matcher.quoteReplacement(v instanceof Texte t ? t.en(francais) : String.valueOf(v)));
        }
        return m.appendTail(s).toString();
    }

    public void dire(CommandSender qui, String couleur) {
        qui.sendRichMessage(couleur + en(francais(qui)));
    }

    /** Pour le journal du serveur. */
    @Override
    public String toString() {
        return en(francais(null));
    }

    /** Un refus à expliquer à la personne, dans sa langue. */
    public static final class Refus extends IOException {
        private final transient Texte texte;

        public Refus(String modele, Object... valeurs) {
            this(de(modele, valeurs));
        }

        public Refus(Texte texte) {
            super(texte.toString());
            this.texte = texte;
        }
    }

    public static Texte raison(Exception ex) {
        return ex instanceof Refus r ? r.texte : ex instanceof IOException ? de("{}", ex.getMessage()) : de("erreur (détail dans la console)");
    }
}
