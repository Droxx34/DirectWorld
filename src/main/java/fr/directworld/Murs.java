package fr.directworld;

import fr.directworld.Registre.Fait;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.block.TileState;
import org.bukkit.block.data.Bisected;
import org.bukkit.block.data.BlockData;
import org.bukkit.block.data.type.Bed;
import org.bukkit.block.data.type.Stairs;
import org.bukkit.block.data.type.TrapDoor;

/**
 * Murs et passages d'un plan : de vrais blocs, posés sans physique. Chaque case changée garde son bloc d'avant, écrit
 * AVANT de toucher au monde : l'annulation remet tout, même après un redémarrage. Une case changée depuis à la main n'est
 * plus à nous : on la laisse.
 */
final class Murs {

    private static final String AIR = "minecraft:air";
    private static final Set<Material> HERBES = Set.of(Material.GRASS_BLOCK, Material.MYCELIUM);

    private Murs() {
    }

    /** Écrit le fichier d'annulation ; faux si le disque refuse. */
    interface Noter {
        boolean noter(Map<Case, Fait> faits);
    }

    /** Pourquoi le serveur ne peut pas poser ces blocs, ou null. */
    static Texte refus(Plan p) {
        for (String s : p.blocs == null ? List.<String>of() : p.blocs.palette) {
            BlockData bd;
            try {
                bd = Bukkit.createBlockData(s);
            } catch (IllegalArgumentException ex) {
                return Texte.de("le bloc « {} » n'existe pas", s);
            }
            if (bd.getMaterial() == Material.BARRIER || bd.createBlockState() instanceof TileState) {
                return Texte.de("le bloc « {} » se pose à la main", s);
            }
        }
        return null;
    }

    private static BlockData lu(Map<String, BlockData> lus, String s) {
        return lus.computeIfAbsent(s, Bukkit::createBlockData);
    }

    /** L'autre moitié d'une porte, d'une plante haute ou d'un lit, sinon null. */
    private static Block moitie(Block b) {
        BlockData bd = b.getBlockData();
        Block c = null;
        if (bd instanceof Bisected bi && !(bd instanceof Stairs) && !(bd instanceof TrapDoor)) {
            c = b.getRelative(bi.getHalf() == Bisected.Half.TOP ? BlockFace.DOWN : BlockFace.UP);
        } else if (bd instanceof Bed bed) {
            c = b.getRelative(bed.getPart() == Bed.Part.HEAD ? bed.getFacing().getOppositeFace() : bed.getFacing());
        }
        return c != null && c.getType() == b.getType() ? c : null;
    }

    /** Remet le bloc d'avant ; faux s'il faut attendre (un meuble occupe la case). */
    private static boolean rendre(World w, Case c, Fait f, Map<String, BlockData> lus) {
        Block b = c.bloc(w);
        if (b.getType() == Material.BARRIER) {
            return false;
        }
        if (b.getType() == lu(lus, f.mis()).getMaterial()) {
            b.setBlockData(lu(lus, f.avant()), false);
        }
        return true;
    }

    /** Remet les blocs d'avant ; ce qui reste dans « faits » attend qu'un meuble s'en aille. Rend le nombre remis. */
    static int annuler(World w, Map<Case, Fait> faits) {
        Map<String, BlockData> lus = new HashMap<>();
        int n = faits.size();
        faits.entrySet().removeIf(e -> rendre(w, e.getKey(), e.getValue(), lus));
        return n - faits.size();
    }

    /**
     * Met les blocs voulus. « faits » : les cases de la pose d'avant, mises à jour. Rend le nombre de cases du plan en place,
     * ou -1 si l'annulation n'a pas pu s'écrire : rien n'est alors changé.
     */
    static int poser(World w, Map<Case, Fait> faits, Map<Case, String> plan, Set<Case> meubles, Set<Case> vivants,
                     List<Texte> refuses, Noter noter) {
        Map<String, BlockData> lus = new HashMap<>();
        Map<Case, String> voulus = new LinkedHashMap<>(plan);
        for (Case c : plan.keySet()) {
            Block m = faits.containsKey(c) || c.horsMonde(w) ? null : moitie(c.bloc(w));
            if (m != null) {
                voulus.putIfAbsent(Case.de(m), AIR);
            }
        }
        Map<Case, Fait> aRendre = new LinkedHashMap<>(faits), neufs = new LinkedHashMap<>(), suite = new LinkedHashMap<>(faits);
        aRendre.keySet().removeAll(voulus.keySet());
        int place = 0;
        for (var e : voulus.entrySet()) {
            Case c = e.getKey();
            BlockData bd = lu(lus, e.getValue());
            Fait vieux = faits.get(c);
            boolean vide = bd.getMaterial().isAir();
            Block b = c.horsMonde(w) ? null : c.bloc(w);
            if (b != null && vide && vieux != null && (b.getType() == Material.BARRIER || b.isEmpty())) {
                suite.put(c, new Fait(vieux.avant(), AIR));   // passage déjà ouvert ; un meuble y est peut-être
                place++;
                continue;
            }
            Texte non = b == null ? Texte.de("hors du monde")
                    : b.getType() == Material.BARRIER || !vide && meubles.contains(c) ? Texte.de("un meuble est à cette place")
                    : !vide && vivants.contains(c) ? Texte.de("un joueur, un animal ou un monstre est à cette place")
                    : !b.isEmpty() && b.getState(false) instanceof TileState ? Texte.de("ce bloc (coffre, panneau…) s'enlève à la main") : null;
            if (non != null) {
                refuses.add(Texte.de("bloc en {} : {}", c, non));
                continue;
            }
            place++;
            boolean aNous = vieux != null && b.getType() == lu(lus, vieux.mis()).getMaterial();
            String ici = b.getBlockData().getAsString();
            if (!aNous && ici.equals(bd.getAsString())) {
                suite.remove(c);   // déjà ce bloc-là, et pas de notre fait
                continue;
            }
            Fait f = new Fait(aNous ? vieux.avant() : ici, bd.getAsString());
            suite.put(c, f);
            neufs.put(c, f);
            // sous un bloc, le jeu change peu à peu l'herbe en terre : l'annulation la remet
            Case d = new Case(c.x(), c.y() - 1, c.z());
            if (bd.getMaterial().isOccluding() && !voulus.containsKey(d) && !d.horsMonde(w)) {
                BlockData sol = d.bloc(w).getBlockData();
                Fait avant = faits.get(d);
                if (avant != null) {
                    aRendre.remove(d);
                } else if (HERBES.contains(sol.getMaterial())) {
                    suite.put(d, new Fait(sol.getAsString(), "minecraft:dirt"));
                }
            }
        }
        if (!noter.noter(suite)) {
            return -1;
        }
        List<Block> changes = new ArrayList<>();
        for (var e : aRendre.entrySet()) {
            if (rendre(w, e.getKey(), e.getValue(), lus)) {
                suite.remove(e.getKey());
                changes.add(e.getKey().bloc(w));
            }
        }
        for (var e : neufs.entrySet()) {
            Block b = e.getKey().bloc(w);
            b.setBlockData(lu(lus, e.getValue().mis()), false);
            changes.add(b);
        }
        Raccords.autour(changes, (b, avant, apres) -> suite.compute(Case.de(b),
                (c, f) -> new Fait(f == null ? avant.getAsString() : f.avant(), apres.getAsString())));
        faits.clear();
        faits.putAll(suite);
        noter.noter(faits);
        return place;
    }

    /** La zone sans la pose du même nom, qui sera remplacée. */
    static Map<Case, BlockData> sansNous(World w, Map<Case, Fait> faits) {
        Map<Case, BlockData> l = new HashMap<>();
        Map<String, BlockData> lus = new HashMap<>();
        for (var e : faits.entrySet()) {
            Material m = e.getKey().horsMonde(w) ? null : e.getKey().bloc(w).getType();
            if (m == Material.BARRIER || m == lu(lus, e.getValue().mis()).getMaterial()) {
                l.put(e.getKey(), lu(lus, e.getValue().avant()));
            }
        }
        return l;
    }
}
