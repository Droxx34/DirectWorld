package fr.directworld;

import com.google.gson.Gson;
import com.google.gson.JsonParseException;
import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import org.bukkit.block.BlockFace;

/** Fichier envoyé par Blender (plans/) et, avec les entités posées, fichier d'annulation (poses/). */
final class Plan {

    static final int FORMAT = 1, MAX_MEUBLES = 3000, MAX_BLOCS = 20000;
    static final Gson GSON = new Gson();
    private static final Set<String> FACES = Set.of("up", "down", "north", "south", "east", "west");

    /** Un meuble : sa case, son lacet, la face touchée (up : au sol) et son décalage en blocs du monde. */
    static final class Place {
        String id, face;
        int x, y, z;
        float yaw, dx, dy, dz;
        /** Une fois posé : son entité. */
        String uuid;

        BlockFace face() {
            return BlockFace.valueOf(face.toUpperCase(Locale.ROOT));
        }

        boolean decale() {
            return Math.abs(dx) + Math.abs(dy) + Math.abs(dz) > 1e-4f;
        }

        boolean pareil(Place p) {
            return id.equals(p.id) && face.equals(p.face) && x == p.x && y == p.y && z == p.z && Math.abs(yaw - p.yaw) < 0.01f
                    && Math.abs(dx - p.dx) + Math.abs(dy - p.dy) + Math.abs(dz - p.dz) < 1e-3f;
        }

        Texte texte() {
            return Texte.de("{} en {} {} {}", id, x, y, z);
        }

        @Override
        public String toString() {
            return texte().toString();
        }
    }

    /** États de blocs, puis x, y, z, numéro d'état pour chaque case. */
    static final class ListeBlocs {
        List<String> palette;
        int[] cases;
    }

    int format = FORMAT;
    String monde;
    List<Place> meubles;
    ListeBlocs blocs;

    /** Lit et vérifie ; l'exception porte un message pour le joueur. */
    static Plan lire(String json) throws IOException {
        Plan p;
        try {
            p = GSON.fromJson(json, Plan.class);
        } catch (JsonParseException e) {
            throw new Texte.Refus("fichier illisible");
        }
        if (p == null || p.meubles == null || p.monde == null) {
            throw new Texte.Refus("fichier incomplet");
        }
        if (p.format != FORMAT) {
            throw new Texte.Refus("fait avec une autre version de l'outil Blender");
        }
        if (p.meubles.size() > MAX_MEUBLES) {
            throw new Texte.Refus("{} meubles, {} au plus", p.meubles.size(), MAX_MEUBLES);
        }
        p.meubles = new ArrayList<>(p.meubles);
        for (Place m : p.meubles) {
            if (m == null || m.id == null || !Float.isFinite(m.yaw)) {
                throw new Texte.Refus("un meuble du plan est incomplet");
            }
            m.face = m.face == null ? "up" : m.face.toLowerCase(Locale.ROOT);
            if (!FACES.contains(m.face)) {
                throw new Texte.Refus("face inconnue pour {}", m.texte());
            }
            if (!(Math.abs(m.dx) <= 0.5f && Math.abs(m.dy) <= 1f && Math.abs(m.dz) <= 0.5f)) {
                throw new Texte.Refus("un meuble est décalé hors de sa case ({})", m.texte());
            }
            m.yaw = (m.yaw % 360f + 360f) % 360f;
        }
        if (p.blocs != null) {
            verifier(p.blocs);
        }
        return p;
    }

    private static void verifier(ListeBlocs b) throws IOException {
        if (b.palette == null || b.palette.stream().anyMatch(s -> s == null) || b.cases == null || b.cases.length % 4 != 0) {
            throw new Texte.Refus("les blocs du plan sont incomplets");
        }
        if (b.cases.length / 4 > MAX_BLOCS) {
            throw new Texte.Refus("{} blocs, {} au plus", b.cases.length / 4, MAX_BLOCS);
        }
        for (int i = 3; i < b.cases.length; i += 4) {
            if (b.cases[i] < 0 || b.cases[i] >= b.palette.size()) {
                throw new Texte.Refus("les blocs du plan sont incomplets");
            }
        }
    }

    Map<Case, String> voulus() {
        Map<Case, String> l = new LinkedHashMap<>();
        for (int i = 0; blocs != null && i < blocs.cases.length; i += 4) {
            l.put(new Case(blocs.cases[i], blocs.cases[i + 1], blocs.cases[i + 2]), blocs.palette.get(blocs.cases[i + 3]));
        }
        return l;
    }

    /** Ceux de la pose d'avant que le nouveau plan demande à l'identique : ils sortent de « aFaire » et ne bougent pas. */
    static List<Place> inchanges(List<Place> avant, List<Place> aFaire, java.util.function.Predicate<Place> enPlace) {
        List<Place> l = new ArrayList<>();
        for (Place p : avant) {
            Place meme = aFaire.stream().filter(q -> q.pareil(p)).findFirst().orElse(null);
            if (meme != null && enPlace.test(p)) {
                aFaire.remove(meme);
                l.add(p);
            }
        }
        return l;
    }
}
