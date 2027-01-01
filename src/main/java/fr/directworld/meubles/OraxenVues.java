package fr.directworld.meubles;

import io.th0rgal.oraxen.api.OraxenItems;
import io.th0rgal.oraxen.mechanics.provided.gameplay.furniture.DisplayEntityProperties;
import io.th0rgal.oraxen.mechanics.provided.gameplay.furniture.FurnitureMechanic;
import io.th0rgal.oraxen.mechanics.provided.gameplay.limitedplacing.LimitedPlacing;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import org.bukkit.NamespacedKey;
import org.bukkit.block.BlockFace;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.entity.ArmorStand;
import org.bukkit.entity.Entity;
import org.bukkit.entity.EntityType;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.ItemFrame;
import org.bukkit.inventory.ItemStack;
import org.bukkit.util.EulerAngle;
import org.bukkit.util.Transformation;
import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;

/** Ce que montrent les meubles d'Oraxen : les calculs de FurnitureMechanic (correctedSpawnLocation, set…Data), puis ceux du jeu. */
final class OraxenVues {

    private static final float PI = (float) Math.PI;

    private OraxenVues() {
    }

    static Map<String, Meubles.Vue> toutes(FurnitureMechanic m, LimitedPlacing p, ConfigurationSection reglages) {
        ItemStack it = m.applyAppearance(OraxenItems.getItemById(m.getItemID()).build(), null);
        String modele = modele(it);
        Map<String, Meubles.Vue> l = new LinkedHashMap<>();
        if (modele == null) {
            return l;
        }
        boolean tout = p == null || !p.isFloor() && !p.isWall() && !p.isRoof();
        if (tout || p.isFloor()) {
            l.put("sol", vue(m, p, reglages, modele, BlockFace.UP, true));
        }
        if (tout || p.isWall()) {
            l.put("mur", vue(m, p, reglages, modele, BlockFace.SOUTH, false));
            l.put("mur_bas", vue(m, p, reglages, modele, BlockFace.SOUTH, true));
        }
        if (tout || p.isRoof()) {
            l.put("plafond", vue(m, p, reglages, modele, BlockFace.DOWN, false));
        }
        return l;
    }

    private static String modele(ItemStack it) {
        return it != null && it.hasItemMeta() && it.getItemMeta().hasItemModel() ? it.getItemMeta().getItemModel().toString() : null;
    }

    /** @param sol il y a un bloc solide dessous : Oraxen traite alors parfois un mur comme un sol */
    private static Meubles.Vue vue(FurnitureMechanic m, LimitedPlacing p, ConfigurationSection reglages, String modele, BlockFace face, boolean sol) {
        String place = m.hasPlacementModels() ? reglages.getString("placements."
                + (face == BlockFace.UP ? "floor" : face == BlockFace.DOWN ? "roof" : "wall") + ".item_model") : null;
        NamespacedKey autre = place == null ? null : NamespacedKey.fromString(place);
        String vu = autre == null ? modele : autre.toString();
        if (m.getFurnitureEntityType() == EntityType.ITEM_DISPLAY) {
            return affichage(m, p, vu, face, sol);
        }
        if (m.getFurnitureEntityType() == EntityType.ARMOR_STAND) {
            // (de côté, Oraxen tourne ce décalage à l'envers du meuble : l'aperçu n'est juste qu'à 0 et 180)
            Vector3f d = decalage(reglages);
            return new Meubles.Vue(vu, "head", new Matrix4f().translate(d.x, d.y - 0.5f, d.z)
                    .mul(tete(reglages.getBoolean("small", true), 0, new Vector3f())).get(new float[16]), null);
        }
        boolean debout = p != null && p.isFloor() && !p.isWall() && sol;
        return new Meubles.Vue(vu, "fixed", cadre(debout ? BlockFace.UP : face, 0).get(new float[16]), null);
    }

    static Vector3f decalage(ConfigurationSection reglages) {
        return vecteur(reglages.getString("properties.translation", reglages.getString("properties.offset")));
    }

    private static Vector3f vecteur(String s) {
        String[] t = s == null ? new String[0] : s.split("[ ,]+");
        try {
            return t.length == 3 ? new Vector3f(Float.parseFloat(t[0]), Float.parseFloat(t[1]), Float.parseFloat(t[2])) : new Vector3f();
        } catch (NumberFormatException e) {
            return new Vector3f();
        }
    }

    private static Meubles.Vue affichage(FurnitureMechanic m, LimitedPlacing p, String modele, BlockFace face, boolean sol) {
        DisplayEntityProperties d = m.getDisplayEntityProperties();
        boolean fixe = d.getDisplayTransform() == ItemDisplay.ItemDisplayTransform.FIXED, cote = face.getModY() == 0;
        boolean parTerre = face == BlockFace.UP || cote && sol, mur = p != null && p.isWall(), plafond = p != null && p.isRoof();
        Vector3f ou = new Vector3f(0, fixe && parTerre ? -0.5f : 0, 0);
        if (d.getDisplayTransform() == ItemDisplay.ItemDisplayTransform.NONE || mur || plafond) {
            float k = d.hasScale() ? d.getScale().y() : 1;
            if (fixe && mur && cote) {
                ou.z -= 0.49f * k;
            }
            if (plafond && face == BlockFace.DOWN) {
                float haut = 1;
                for (FurnitureMechanic.FurnitureHitbox h : m.hasHitbox() ? m.getHitboxes() : java.util.List.<FurnitureMechanic.FurnitureHitbox>of()) {
                    haut = Math.max(haut, h.height());
                }
                ou.y += fixe ? 0.49f : 1 - haut;
            }
        }
        float yaw = 0, pitch = 0;
        if (p != null && fixe) {
            pitch = p.isFloor() && parTerre ? -90 : plafond && face == BlockFace.DOWN ? 90 : 0;
            yaw = plafond && face == BlockFace.DOWN ? -180 : 0;   // contre un mur : celui du mur, donc 0 au sud
        }
        Vector3f t = d.hasTranslation() ? d.getTranslation() : new Vector3f();
        Vector3f s = d.hasScale() ? d.getScale() : new Vector3f(fixe ? 0.5f : 1);
        return new Meubles.Vue(modele, contexte(d.getDisplayTransform()), new Matrix4f().translate(ou)
                .mul(affiche(yaw, pitch, new Transformation(t, m.getDisplayModelRotation(), s, new Quaternionf()))).get(new float[16]), null);
    }

    private static String contexte(ItemDisplay.ItemDisplayTransform t) {
        return t.name().toLowerCase(Locale.ROOT);
    }

    static Meubles.Vue posee(Entity e) {
        if (e instanceof ItemDisplay d) {
            String modele = modele(d.getItemStack());
            return modele == null ? null : new Meubles.Vue(modele, contexte(d.getItemDisplayTransform()),
                    affiche(e.getYaw(), e.getPitch(), d.getTransformation()).get(new float[16]), null);
        }
        if (e instanceof ItemFrame c) {
            String modele = modele(c.getItem());
            BlockFace f = c.getFacing();
            return modele == null ? null : new Meubles.Vue(modele, "fixed", new Matrix4f()
                    .translate(f.getModX() * 0.46875f, f.getModY() * 0.46875f, f.getModZ() * 0.46875f)
                    .mul(cadre(f, c.getRotation().ordinal())).get(new float[16]), null);
        }
        if (e instanceof ArmorStand a && a.getEquipment() != null) {
            String modele = modele(a.getEquipment().getHelmet());
            EulerAngle t = a.getHeadPose();
            return modele == null ? null : new Meubles.Vue(modele, "head",
                    tete(a.isSmall(), a.getYaw(), new Vector3f((float) t.getX(), (float) t.getY(), (float) t.getZ())).get(new float[16]), null);
        }
        return null;
    }

    // ───────────────────────────── comme le jeu les dessine

    /** Une entité « item_display ». */
    static Matrix4f affiche(float yaw, float pitch, Transformation t) {
        return new Matrix4f().rotate(new Quaternionf().rotationYXZ((float) Math.toRadians(-yaw), (float) Math.toRadians(pitch), 0))
                .translate(t.getTranslation()).rotate(t.getLeftRotation()).scale(t.getScale()).rotate(t.getRightRotation()).rotateY(PI);
    }

    /** L'objet d'un cadre invisible, depuis le centre de sa case. */
    private static Matrix4f cadre(BlockFace face, int cran) {
        float yaw = switch (face) {
            case WEST -> 90;
            case NORTH -> 180;
            case EAST -> 270;
            default -> 0;
        };
        return new Matrix4f().rotateX((float) Math.toRadians(-90 * face.getModY())).rotateY((float) Math.toRadians(180 - yaw))
                .translate(0, 0, 0.5f).rotateZ(cran * PI / 4).scale(0.5f);
    }

    /** L'objet sur la tête d'un porte-armure, depuis ses pieds. Petit porte-armure : à peu près. */
    private static Matrix4f tete(boolean petit, float yaw, Vector3f pose) {
        Matrix4f m = new Matrix4f().rotateY((float) Math.toRadians(180 - yaw)).scale(-1, -1, 1).translate(0, -1.501f, 0);
        if (petit) {
            m.scale(0.75f).translate(0, 1, 0);
        }
        return m.translate(0, 1 / 16f, 0).rotateZYX(pose.z, pose.y, pose.x).translate(0, -0.25f, 0).rotateY(PI).scale(0.625f, -0.625f, -0.625f);
    }
}
