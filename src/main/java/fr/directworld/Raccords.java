package fr.directworld;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.bukkit.Material;
import org.bukkit.Tag;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.block.BlockSupport;
import org.bukkit.block.data.BlockData;
import org.bukkit.block.data.MultipleFacing;
import org.bukkit.block.data.type.Gate;
import org.bukkit.block.data.type.Wall;

/**
 * Raccords des murets, barrières, vitres et barreaux après une pose sans physique : chaque bloc de ce genre, autour des
 * cases changées, reprend la forme que le jeu lui donnerait. Mêmes règles que le jeu.
 */
final class Raccords {

    /** Prévenu de chaque bloc changé : la case, sa forme d'avant et la nouvelle. */
    interface Noter {
        void ajouter(Block b, BlockData avant, BlockData apres);
    }

    private static final BlockFace[] COTES = {BlockFace.NORTH, BlockFace.EAST, BlockFace.SOUTH, BlockFace.WEST};

    private Raccords() {
    }

    /** Les cases changées, leurs 4 voisins et la case du dessous (sa hauteur dépend du dessus) ; de haut en bas. */
    static void autour(Collection<Block> centres, Noter a) {
        Map<Long, Block> t = new HashMap<>();
        for (Block c : centres) {
            mettre(t, c);
            for (BlockFace f : COTES) {
                mettre(t, c.getRelative(f));
            }
            mettre(t, c.getRelative(BlockFace.DOWN));
        }
        List<Block> l = new ArrayList<>(t.values());
        l.sort(Comparator.comparingInt(Block::getY).reversed());
        for (Block b : l) {
            BlockData d = b.getBlockData();
            BlockData n = forme(b, d);
            if (n != null && !n.equals(d)) {
                if (a != null) {
                    a.ajouter(b, d, n);
                }
                b.setBlockData(n, false);
            }
        }
    }

    private static void mettre(Map<Long, Block> t, Block b) {
        if (b.getY() < b.getWorld().getMinHeight() || b.getY() >= b.getWorld().getMaxHeight()) {
            return;
        }
        t.putIfAbsent(((long) b.getX() & 0x3FFFFFF) << 38 | ((long) b.getZ() & 0x3FFFFFF) << 12 | (b.getY() & 0xFFF), b);
    }

    /** La forme voulue, ou null si ce bloc ne se raccorde pas. */
    static BlockData forme(Block b, BlockData d) {
        Material m = d.getMaterial();
        if (d instanceof Wall w) {
            Wall n = (Wall) w.clone();
            BlockData hd = b.getRelative(BlockFace.UP).getBlockData();
            Wall hw = hd instanceof Wall x ? x : null;
            boolean couvert = hd.isFaceSturdy(BlockFace.DOWN, BlockSupport.FULL);
            for (BlockFace f : COTES) {
                boolean lie = relieMuret(b.getRelative(f).getBlockData(), f);
                n.setHeight(f, !lie ? Wall.Height.NONE : couvert || hw != null && hw.getHeight(f) != Wall.Height.NONE ? Wall.Height.TALL : Wall.Height.LOW);
            }
            n.setUp(poteau(n, hd, hw));
            return n;
        }
        if (d instanceof MultipleFacing mf && (Tag.FENCES.isTagged(m) || barreaux(m))) {
            MultipleFacing n = (MultipleFacing) mf.clone();
            for (BlockFace f : COTES) {
                if (n.getAllowedFaces().contains(f)) {
                    BlockData v = b.getRelative(f).getBlockData();
                    n.setFace(f, Tag.FENCES.isTagged(m) ? relieBarriere(m, v, f) : relieVitre(v, f));
                }
            }
            return n;
        }
        return null;
    }

    /** Vitres et barreaux (fer, cuivre) : ils se raccordent comme des barreaux. */
    private static boolean barreaux(Material m) {
        String n = m.name();
        return n.endsWith("GLASS_PANE") || n.endsWith("_BARS");
    }

    /** Blocs pleins auxquels le jeu ne raccorde rien (feuillages, barrières invisibles des meubles, citrouilles…). */
    private static boolean exception(Material m) {
        return Tag.LEAVES.isTagged(m) || Tag.SHULKER_BOXES.isTagged(m) || m == Material.BARRIER || m == Material.CARVED_PUMPKIN
                || m == Material.JACK_O_LANTERN || m == Material.MELON || m == Material.PUMPKIN;
    }

    /** Face pleine tournée vers nous (f : de nous vers le voisin). */
    private static boolean plein(BlockData v, BlockFace f) {
        return !exception(v.getMaterial()) && v.isFaceSturdy(f.getOppositeFace(), BlockSupport.FULL);
    }

    /** Portillon dans l'axe : ses montants sont de notre côté. */
    private static boolean portillon(BlockData v, BlockFace f) {
        return v instanceof Gate g && Tag.FENCE_GATES.isTagged(v.getMaterial()) && axeX(g.getFacing()) != axeX(f);
    }

    private static boolean axeX(BlockFace f) {
        return f == BlockFace.EAST || f == BlockFace.WEST;
    }

    private static boolean relieMuret(BlockData v, BlockFace f) {
        Material vm = v.getMaterial();
        return Tag.WALLS.isTagged(vm) || barreaux(vm) || portillon(v, f) || plein(v, f);
    }

    private static boolean relieBarriere(Material soi, BlockData v, BlockFace f) {
        Material vm = v.getMaterial();
        boolean meme = Tag.FENCES.isTagged(vm) && Tag.WOODEN_FENCES.isTagged(vm) == Tag.WOODEN_FENCES.isTagged(soi);
        return meme || portillon(v, f) || plein(v, f);
    }

    private static boolean relieVitre(BlockData v, BlockFace f) {
        Material vm = v.getMaterial();
        return barreaux(vm) || Tag.WALLS.isTagged(vm) || plein(v, f);
    }

    /** Poteau du muret (règle du jeu) : bout, angle, croisement ou seul ; pas au milieu d'une ligne droite, sauf objet posé dessus. */
    private static boolean poteau(Wall w, BlockData dessus, Wall muretDessus) {
        if (muretDessus != null && muretDessus.isUp()) {
            return true;
        }
        boolean n = w.getHeight(BlockFace.NORTH) == Wall.Height.NONE, s = w.getHeight(BlockFace.SOUTH) == Wall.Height.NONE;
        boolean e = w.getHeight(BlockFace.EAST) == Wall.Height.NONE, o = w.getHeight(BlockFace.WEST) == Wall.Height.NONE;
        if (n && s && e && o || n != s || e != o) {
            return true;
        }
        boolean hautNS = w.getHeight(BlockFace.NORTH) == Wall.Height.TALL && w.getHeight(BlockFace.SOUTH) == Wall.Height.TALL;
        boolean hautEO = w.getHeight(BlockFace.EAST) == Wall.Height.TALL && w.getHeight(BlockFace.WEST) == Wall.Height.TALL;
        if (hautNS || hautEO) {
            return false;
        }
        return Tag.WALL_POST_OVERRIDE.isTagged(dessus.getMaterial()) || dessus.isFaceSturdy(BlockFace.DOWN, BlockSupport.CENTER);
    }
}
