package fr.directworld.meubles;

import fr.directworld.Texte;
import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;
import java.awt.image.BufferedImage;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.Base64;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;
import javax.imageio.ImageIO;
import javax.imageio.ImageReader;
import javax.imageio.stream.ImageInputStream;
import org.bukkit.Bukkit;

/**
 * Un meuble créé dans Blender (nouveaux/&lt;id&gt;.json, écrit par nouveau.py). Tout est compté tourné à 0 : face au sud, en
 * blocs du monde depuis le centre de sa case.
 *
 * @param cases       blocs occupés
 * @param solide      on ne passe pas au travers
 * @param clic        rien, asseoir, coffre ou commande
 * @param sieges      le dessus de l'assise, si clic = asseoir
 * @param rangees     lignes du coffre
 * @param commande    lancée par le joueur qui clique, avec ses droits à lui ; &lt;player&gt; : son nom
 * @param deplacement où va le centre (8, 8, 8) du modèle ; son avant (-z) est alors au sud
 * @param echelle     agrandissement du modèle (un modèle ne dépasse pas 3 blocs)
 * @param modele      elements et display d'un modèle de Minecraft ; « #0 » : l'image
 * @param image       PNG en base64
 * @param lisse       faces rondes ou penchées (Minecraft 26.1 au moins), ou null : 14 nombres chacune, voir face()
 * @param icone       PNG en base64 d'un meuble lisse, pour l'inventaire et la main
 * @param categorie   sa catégorie, en français puis en anglais, ou null (outil Blender d'avant la 0.10)
 */
public record Nouveau(int format, String id, String nom, String pose, List<int[]> cases, boolean solide, String clic, List<float[]> sieges,
                      int rangees, String commande, float[] deplacement, float echelle, JsonObject modele, String image,
                      List<float[]> lisse, String icone, List<String> categorie) {

    public static final int FORMAT = 2;
    private static final int MAX_CUBES = 512, MAX_IMAGE = 1024, MAX_BLOCS = 6, MAX_FACES = 4000;
    /** Les deux formes que tous les meubles lisses partagent : un carré, et sa moitié. */
    private static final List<String> FORMES = List.of("carre", "triangle");

    /** Lit et vérifie : rien de ce qui en sort ne peut écrire ailleurs ni casser le pack. */
    public static Nouveau lire(String texte, String id) throws IOException {
        Nouveau n;
        try {
            n = new Gson().fromJson(texte, Nouveau.class);
            Texte non = n == null ? Texte.de("fichier vide") : n.refus(id);
            if (non != null) {
                throw new Texte.Refus(non);
            }
        } catch (JsonParseException | IllegalStateException | IllegalArgumentException | NullPointerException | UnsupportedOperationException ex) {
            throw new Texte.Refus("fichier abîmé, renvoie-le depuis Blender");
        }
        return n;
    }

    private Texte refus(String voulu) throws IOException {
        if (format != FORMAT && format != 1) {
            return Texte.de("l'outil Blender et le plugin n'ont pas la même version");
        }
        if (!voulu.equals(id) || nom.isBlank() || nom.length() > 60 || !nom.chars().allMatch(c -> c >= ' ')) {
            return Texte.de("nom incorrect");
        }
        if (categorie != null && (categorie.size() != 2 || !categorie.stream().allMatch(c -> c.matches("[\\p{L}\\p{N} '-]{1,40}")))) {
            return Texte.de("réglage inconnu");
        }
        if (!Set.of("sol", "mur", "plafond").contains(pose) || !Set.of("rien", "asseoir", "coffre", "commande").contains(clic)) {
            return Texte.de("réglage inconnu");
        }
        if (cases.isEmpty() || cases.size() > MAX_BLOCS * MAX_BLOCS * MAX_BLOCS
                || cases.stream().anyMatch(c -> c.length != 3 || Math.abs(c[0]) > MAX_BLOCS || Math.abs(c[1]) > MAX_BLOCS || Math.abs(c[2]) > MAX_BLOCS)) {
            return Texte.de("trop grand : {} blocs au plus de chaque côté", MAX_BLOCS);
        }
        if (clic.equals("asseoir") && (sieges.isEmpty() || sieges.size() > MAX_BLOCS || !sieges.stream().allMatch(Nouveau::proche))
                || clic.equals("coffre") && (rangees < 1 || rangees > 6)
                || clic.equals("commande") && !commande.matches("[^\\p{Cntrl}]{1,200}")) {
            return Texte.de("réglage « au clic » incorrect");
        }
        if (!proche(deplacement) || !(echelle >= 1 && echelle <= 2)) {
            return Texte.de("position incorrecte");
        }
        if (estLisse()) {
            if (!lisseConnu(Bukkit.getMinecraftVersion())) {
                return Texte.de("un meuble lisse demande Minecraft 26.1 ou plus, sur le serveur et chez les joueurs");
            }
            if (lisse.size() > MAX_FACES) {
                return Texte.de("{} faces lisses : {} au plus", lisse.size(), MAX_FACES);
            }
            for (float[] f : lisse) {
                if (f.length != 14 || (f[0] != 0 && f[0] != 1) || !(f[1] >= 0 && f[1] <= 0xFFFFFF)) {
                    return Texte.de("une face est incorrecte");
                }
                for (int i = 2; i < 14; i++) {
                    if (!(Math.abs(f[i]) <= 16)) {
                        return Texte.de("une face est trop grande");
                    }
                }
            }
            Texte non = image(icone);
            if (non != null || modele == null) {
                return non;
            }
        }
        modele.getAsJsonObject("display").size();
        JsonArray l = modele.getAsJsonArray("elements");
        if (l.isEmpty() || l.size() > MAX_CUBES) {
            return Texte.de("{} cubes : {} au plus", l.size(), MAX_CUBES);
        }
        for (JsonElement e : l) {
            for (String bout : List.of("from", "to")) {
                JsonArray p = e.getAsJsonObject().getAsJsonArray(bout);
                for (int i = 0; i < 3; i++) {
                    if (!(p.get(i).getAsFloat() >= -16 && p.get(i).getAsFloat() <= 32)) {
                        return Texte.de("un cube dépasse ce que Minecraft accepte");
                    }
                }
            }
        }
        return image(image);
    }

    private static Texte image(String base64) throws IOException {
        try (ImageInputStream s = ImageIO.createImageInputStream(new ByteArrayInputStream(Base64.getDecoder().decode(base64)))) {
            ImageReader r = ImageIO.getImageReadersByFormatName("png").next();
            r.setInput(s);
            if (r.getWidth(0) > MAX_IMAGE || r.getHeight(0) > MAX_IMAGE) {
                return Texte.de("image trop grande : {} pixels au plus", MAX_IMAGE);
            }
            r.read(0);
            r.dispose();
        }
        return null;
    }

    private static boolean proche(float[] p) {
        return p.length == 3 && Math.abs(p[0]) <= 8 && Math.abs(p[1]) <= 8 && Math.abs(p[2]) <= 8;
    }

    public boolean estLisse() {
        return lisse != null && !lisse.isEmpty();
    }

    /** Minecraft sait placer et teinter chaque morceau d'un objet depuis 26.1. */
    static boolean lisseConnu(String minecraft) {
        String[] v = minecraft.split("[.-]");
        int a = Integer.parseInt(v[0]);
        return a > 26 || a == 26 && v.length > 1 && Integer.parseInt(v[1].replaceAll("\\D.*", "") + "0") >= 10;
    }

    // ───────────────────────────── ses fichiers dans le pack, depuis assets/directworld

    /** L'objet à montrer : une définition à nous pour un meuble lisse ; sinon le plugin de meubles fait la sienne. */
    String definition() {
        return "directworld:" + id;
    }

    /** Ceux d'un seul meuble ; les formes partagées restent. */
    static List<String> chemins(String id) {
        return List.of("models/item/" + id + ".json", "textures/item/" + id + ".png", "items/" + id + ".json", "models/item/icone/" + id + ".json",
                "textures/item/icone/" + id + ".png");
    }

    Map<String, byte[]> pack() {
        Map<String, byte[]> l = new LinkedHashMap<>();
        if (modele != null) {
            JsonObject m = modele.deepCopy(), tete = new JsonObject();
            m.add("textures", textures(id));
            JsonArray taille = new JsonArray();
            for (int i = 0; i < 3; i++) {
                taille.add(echelle);
            }
            tete.add("scale", taille);
            m.getAsJsonObject("display").add("head", tete);
            l.put("models/item/" + id + ".json", texte(m));
            l.put("textures/item/" + id + ".png", Base64.getDecoder().decode(image));
        }
        if (!estLisse()) {
            return l;
        }
        for (String f : FORMES) {
            JsonObject m = new JsonObject();
            m.add("textures", textures("lisse/" + f));
            m.add("elements", JsonParser.parseString("[{'from':[0,0,0],'to':[16,16,0],'faces':{'south':{'uv':[0,0,16,16],'texture':'#0','tintindex':0}}}]"));
            l.put("models/item/lisse/" + f + ".json", texte(m));
            l.put("textures/item/lisse/" + f + ".png", forme(f.equals("triangle")));
        }
        JsonObject plate = new JsonObject(), images = new JsonObject();
        images.addProperty("layer0", "directworld:item/icone/" + id);
        plate.addProperty("parent", "minecraft:item/generated");
        plate.add("textures", images);
        l.put("models/item/icone/" + id + ".json", texte(plate));
        l.put("textures/item/icone/" + id + ".png", Base64.getDecoder().decode(icone));
        JsonArray morceaux = new JsonArray();
        if (modele != null) {
            morceaux.add(montrer(id));
        }
        lisse.forEach(f -> morceaux.add(face(f)));
        // posé : en relief ; dans l'inventaire et la main : son image, bien plus légère
        JsonObject tout = new JsonObject(), cas = new JsonObject(), choix = new JsonObject(), racine = new JsonObject();
        tout.addProperty("type", "minecraft:composite");
        tout.add("models", morceaux);
        cas.add("when", JsonParser.parseString("['none','head']"));
        cas.add("model", tout);
        JsonArray liste = new JsonArray();
        liste.add(cas);
        choix.addProperty("type", "minecraft:select");
        choix.addProperty("property", "minecraft:display_context");
        choix.add("cases", liste);
        choix.add("fallback", montrer("icone/" + id));
        racine.add("model", choix);
        l.put("items/" + id + ".json", texte(racine));
        return l;
    }

    /**
     * Ce que Blender reçoit une fois le meuble au catalogue : sa fiche et ses fichiers du pack, pour le montrer sans reprendre
     * toute la zone ni tout le pack.
     */
    public byte[] arrivee(Meubles.Fiche f, long quand) throws IOException {
        Map<String, Meubles.Vue> vues = new LinkedHashMap<>();
        f.vues().forEach((k, v) -> vues.put(k, new Meubles.Vue(definition(), v.contexte(), v.matrice(), v.plus())));
        JsonObject o = new JsonObject();
        o.addProperty("format", 1);
        o.addProperty("quand", quand);
        o.addProperty("categorie", categorie == null ? null : categorie.get(0));
        o.add("fiche", new Gson().toJsonTree(new Meubles.Fiche(f.id(), f.nom(), f.dossier(), definition(), f.materiau(), f.surfaces(), f.barrieres(),
                f.libre(), vues, f.cases())));
        Map<String, byte[]> l = pack();
        JsonObject simple = new JsonObject();
        simple.add("model", montrer(id));
        l.putIfAbsent("items/" + id + ".json", texte(simple));
        ByteArrayOutputStream s = new ByteArrayOutputStream();
        try (ZipOutputStream z = new ZipOutputStream(s)) {
            z.putNextEntry(new ZipEntry("arrivee.json"));
            z.write(texte(o));
            for (Map.Entry<String, byte[]> e : l.entrySet()) {
                z.putNextEntry(new ZipEntry("assets/directworld/" + e.getKey()));
                z.write(e.getValue());
            }
        }
        return s.toByteArray();
    }

    private static JsonObject montrer(String nom) {
        JsonObject o = new JsonObject();
        o.addProperty("type", "minecraft:model");
        o.addProperty("model", "directworld:item/" + nom);
        return o;
    }

    /** Forme (0 : carré, 1 : triangle), couleur 0xRRVVBB, puis trois lignes de quatre nombres : le carré de 1 bloc étiré à sa place. */
    private static JsonObject face(float[] f) {
        JsonObject o = montrer("lisse/" + FORMES.get((int) f[0])), teinte = new JsonObject();
        int c = (int) f[1];
        JsonArray couleur = new JsonArray(), teintes = new JsonArray(), place = new JsonArray();
        for (int d = 16; d >= 0; d -= 8) {
            couleur.add(Math.round((c >> d & 255) / 255f * 1e4f) / 1e4f);
        }
        teinte.addProperty("type", "minecraft:constant");
        teinte.add("value", couleur);
        teintes.add(teinte);
        for (int i = 2; i < 14; i++) {
            place.add(f[i]);
        }
        for (int i = 0; i < 4; i++) {
            place.add(i / 3);
        }
        o.add("tints", teintes);
        o.add("transformation", place);
        return o;
    }

    private static byte[] forme(boolean triangle) {
        int n = triangle ? 64 : 16;
        BufferedImage im = new BufferedImage(n, n, BufferedImage.TYPE_INT_ARGB);
        for (int y = 0; y < n; y++) {
            for (int x = 0; x < n; x++) {
                im.setRGB(x, y, !triangle || x <= y ? 0xFFFFFFFF : 0);
            }
        }
        ByteArrayOutputStream s = new ByteArrayOutputStream();
        try {
            ImageIO.write(im, "png", s);
        } catch (IOException ex) {
            throw new UncheckedIOException(ex);
        }
        return s.toByteArray();
    }

    private static JsonObject textures(String nom) {
        JsonObject o = new JsonObject();
        o.addProperty("0", "directworld:item/" + nom);
        o.addProperty("particle", "directworld:item/" + nom);
        return o;
    }

    private static byte[] texte(JsonObject o) {
        return o.toString().getBytes(StandardCharsets.UTF_8);
    }
}
