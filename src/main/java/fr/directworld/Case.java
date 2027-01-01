package fr.directworld;

import org.bukkit.World;
import org.bukkit.block.Block;

record Case(int x, int y, int z) {

    static Case de(Block b) {
        return new Case(b.getX(), b.getY(), b.getZ());
    }

    Block bloc(World w) {
        return w.getBlockAt(x, y, z);
    }

    boolean horsMonde(World w) {
        return y < w.getMinHeight() || y >= w.getMaxHeight();
    }

    @Override
    public String toString() {
        return x + " " + y + " " + z;
    }
}
