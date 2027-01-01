package fr.directworld;

import com.sk89q.worldedit.IncompleteRegionException;
import com.sk89q.worldedit.WorldEdit;
import com.sk89q.worldedit.bukkit.BukkitAdapter;
import com.sk89q.worldedit.math.BlockVector3;
import com.sk89q.worldedit.regions.CuboidRegion;
import com.sk89q.worldedit.regions.Region;
import org.bukkit.World;
import org.bukkit.entity.Player;

/** La zone à exporter : la sélection de WorldEdit, quelle que soit sa forme, ou une boîte donnée en coordonnées. */
record Zone(World monde, Region region) {

    /** La sélection du joueur, ou null s'il n'en a pas de complète dans ce monde. */
    static Zone choisie(Player j) {
        try {
            Region r = WorldEdit.getInstance().getSessionManager().get(BukkitAdapter.adapt(j))
                    .getSelection(BukkitAdapter.adapt(j.getWorld()));
            return new Zone(j.getWorld(), r.clone());
        } catch (IncompleteRegionException e) {
            return null;
        }
    }

    static Zone boite(World w, int[] c) {
        return new Zone(w, new CuboidRegion(BukkitAdapter.adapt(w), BlockVector3.at(c[0], c[1], c[2]), BlockVector3.at(c[3], c[4], c[5])));
    }

    /** x0, y0, z0, x1, y1, z1, compris, dans la hauteur du monde. */
    int[] bornes() {
        BlockVector3 a = region.getMinimumPoint(), b = region.getMaximumPoint();
        return new int[]{a.x(), Math.max(a.y(), monde.getMinHeight()), a.z(), b.x(), Math.min(b.y(), monde.getMaxHeight() - 1), b.z()};
    }

    boolean contient(int x, int y, int z) {
        return region.contains(BlockVector3.at(x, y, z));
    }
}
