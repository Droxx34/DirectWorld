package fr.directworld.meubles;

import fr.directworld.Texte;
import io.th0rgal.oraxen.api.OraxenFurniture;
import io.th0rgal.oraxen.api.OraxenItems;
import io.th0rgal.oraxen.api.events.furniture.OraxenFurnitureBreakEvent;
import io.th0rgal.oraxen.api.events.furniture.OraxenFurniturePlaceEvent;
import io.th0rgal.oraxen.commands.ReloadCommand;
import io.th0rgal.oraxen.items.ItemBuilder;
import io.th0rgal.oraxen.mechanics.provided.gameplay.furniture.BlockLocation;
import io.th0rgal.oraxen.mechanics.provided.gameplay.furniture.DisplayEntityProperties;
import io.th0rgal.oraxen.mechanics.provided.gameplay.furniture.FurnitureMechanic;
import io.th0rgal.oraxen.mechanics.provided.gameplay.limitedplacing.LimitedPlacing;
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.minimessage.MiniMessage;
import net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.NamespacedKey;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Display;
import org.bukkit.entity.Entity;
import org.bukkit.entity.EntityType;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.util.Transformation;
import org.joml.Vector3f;

/** Meubles d'Oraxen (API lue dans la version 1.222.1). */
public final class Oraxen implements Meubles {

    @Override
    public String plugin() {
        return "Oraxen";
    }

    @Override
    public String pack() {
        return "Oraxen/pack/pack.zip";
    }

    @Override
    public Collection<Fiche> catalogue() {
        List<Fiche> l = new ArrayList<>();
        hauteurs.clear();
        for (Map.Entry<File, Map<String, ItemBuilder>> f : OraxenItems.getMap().entrySet()) {
            String dossier = f.getKey().getName().replaceFirst("\\.ya?ml$", "");
            YamlConfiguration reglages = YamlConfiguration.loadConfiguration(f.getKey());
            for (String id : f.getValue().keySet()) {
                if (posable(id)) {
                    l.add(lire(id, dossier, reglages.getConfigurationSection(id + ".mechanics.furniture")));
                }
            }
        }
        return l;
    }

    @Override
    public Fiche fiche(String id) {
        return OraxenItems.exists(id) && posable(id) ? lire(id, "", null) : null;
    }

    /** Seulement pour un meuble ajouté par DirectWorld : on sait quel fichier lire. */
    @Override
    public Fiche fiche(String id, boolean francais) {
        hauteurs.remove(id);
        return OraxenItems.exists(id) && posable(id)
                ? lire(id, id, YamlConfiguration.loadConfiguration(fichierObjet(id).toFile()).getConfigurationSection(id + ".mechanics.furniture")) : null;
    }

    @Override
    public List<String> ids() {
        return OraxenItems.getMap().values().stream().flatMap(m -> m.keySet().stream()).filter(Oraxen::posable).sorted().toList();
    }

    @Override
    public ItemStack objet(String id) {
        return OraxenItems.exists(id) && posable(id) ? OraxenItems.getItemById(id).build() : null;
    }

    /** Une culture n'est pas un décor : hors de la terre labourée, Oraxen la retire. */
    private static boolean posable(String id) {
        FurnitureMechanic m = OraxenFurniture.isFurniture(id) ? OraxenFurniture.getFurnitureMechanic(id) : null;
        return m != null && !m.farmlandRequired && !m.farmblockRequired;
    }

    /** @param reglages ceux du meuble dans son fichier ; null : sans aperçu */
    private static Fiche lire(String id, String dossier, ConfigurationSection reglages) {
        FurnitureMechanic m = OraxenFurniture.getFurnitureMechanic(id);
        ItemStack it = OraxenItems.getItemById(id).build();
        NamespacedKey modele = it.hasItemMeta() && it.getItemMeta().hasItemModel() ? it.getItemMeta().getItemModel() : null;
        List<int[]> b = new ArrayList<>();
        DisplayEntityProperties d = m.getDisplayEntityProperties();
        boolean descend = m.getFurnitureEntityType() == EntityType.ITEM_DISPLAY && d.hasScale()
                && d.getDisplayTransform() == ItemDisplay.ItemDisplayTransform.NONE;
        // comme FurnitureMechanic : un meuble agrandi a ses barrières plus bas, parfois dans le sol
        int bas = descend ? (int) Math.floor(0.5 - 0.5 * d.getScale().y()) : 0;
        for (BlockLocation c : m.getBarriers()) {
            b.add(new int[]{c.getX(), c.getY() + bas, c.getZ()});
        }
        LimitedPlacing p = m.hasLimitedPlacing() ? m.getLimitedPlacing() : null;
        boolean tout = p == null || !p.isFloor() && !p.isWall() && !p.isRoof();
        return new Fiche(id, nom(it, id), dossier, modele == null ? null : modele.toString(), it.getType().getKey().toString(),
                new Surfaces(tout || p.isFloor(), tout || p.isWall(), tout || p.isRoof()), b,
                m.getFurnitureEntityType() == EntityType.ITEM_DISPLAY, reglages == null ? Map.of() : OraxenVues.toutes(m, p, reglages), null);
    }

    /** De combien les porte-armures d'un meuble sont plus haut que leur case ; relu avec le catalogue. */
    private final Map<String, Float> hauteurs = new HashMap<>();

    @Override
    public Block racine(Entity e) {
        String id = e.getType() == EntityType.ARMOR_STAND ? id(e) : null;
        if (id == null) {
            return e.getLocation().getBlock();
        }
        if (!hauteurs.containsKey(id)) {
            hauteurs.put(id, 0f);
            for (Map.Entry<File, Map<String, ItemBuilder>> f : OraxenItems.getMap().entrySet()) {
                ConfigurationSection r = f.getValue().containsKey(id)
                        ? YamlConfiguration.loadConfiguration(f.getKey()).getConfigurationSection(id + ".mechanics.furniture") : null;
                if (r != null) {
                    hauteurs.put(id, OraxenVues.decalage(r).y);
                }
            }
        }
        return e.getLocation().subtract(0, hauteurs.get(id) - 0.01, 0).getBlock();
    }

    @Override
    public Vue vue(Entity e) {
        return OraxenVues.posee(e);
    }

    private static String nom(ItemStack it, String id) {
        Component c = it.effectiveName();
        String n = PlainTextComponentSerializer.plainText().serialize(c).strip();
        return n.isEmpty() ? id : n;
    }

    @Override
    public String id(Entity e) {
        FurnitureMechanic m = OraxenFurniture.isBaseEntity(e) ? OraxenFurniture.getFurnitureMechanic(e) : null;
        // un siège est un porte-armure caché, marqué comme son meuble : Oraxen le prend pour l'entité principale
        boolean siege = m != null && e.getType() == EntityType.ARMOR_STAND && m.getFurnitureEntityType() != EntityType.ARMOR_STAND;
        return m == null || siege ? null : m.getItemID();
    }

    @Override
    public Entity poser(String id, Location c, float yaw, BlockFace face, Vector3f decalage) {
        Entity e = OraxenFurniture.place(id, c, yaw, face);
        if (e instanceof Display d && decalage.lengthSquared() > 0) {   // l'image seule : les barrières restent sur la grille
            Transformation t = d.getTransformation();
            d.setTransformation(new Transformation(t.getTranslation().add(Meubles.local(e.getYaw(), e.getPitch(), decalage)),
                    t.getLeftRotation(), t.getScale(), t.getRightRotation()));
        }
        return e;
    }

    /** OraxenFurniture.place n'envoie pas cet évènement : Oraxen ne le fait que pour une pose à la main. */
    @Override
    public boolean annoncer(Entity e, Player qui) {
        FurnitureMechanic m = OraxenFurniture.getFurnitureMechanic(e);
        return qui == null || m == null || new OraxenFurniturePlaceEvent(m, e.getLocation().getBlock(), e, qui,
                OraxenItems.getItemById(m.getItemID()).build(), EquipmentSlot.HAND).callEvent();
    }

    @Override
    public boolean retirer(Entity e, Player qui) {
        FurnitureMechanic m = OraxenFurniture.getFurnitureMechanic(e);
        if (qui != null && m != null && !new OraxenFurnitureBreakEvent(m, e, qui, e.getLocation().getBlock()).callEvent()) {
            return false;
        }
        if (m != null && m.getStorage() != null && (m.getStorage().isStorage() || m.getStorage().isShulker())) {
            m.getStorage().dropStorageContent(m, e);   // sans joueur, Oraxen effacerait le contenu
        }
        return OraxenFurniture.remove(e, null);
    }

    // ───────────────────────────── meubles créés dans Blender : un fichier d'objet, un modèle et une image chacun

    private static Path dossier() {
        return Bukkit.getPluginsFolder().toPath().resolve("Oraxen");
    }

    private static Path fichierObjet(String id) {
        return dossier().resolve("items/directworld/" + id + ".yml");
    }

    private static Path assets() {
        return dossier().resolve("pack/assets/directworld");
    }

    private static List<Path> fichiers(String id) {
        return Meubles.fichiers(fichierObjet(id), assets(), id);
    }

    @Override
    public boolean ajoute(String id) {
        return Files.isRegularFile(fichierObjet(id));
    }

    @Override
    public long ajouteLe(String id) {
        return fichierObjet(id).toFile().lastModified();
    }

    @Override
    public void ajouter(Nouveau n) throws IOException {
        if (!ajoute(n.id()) && OraxenItems.exists(n.id())) {
            throw new Texte.Refus("« {} » existe déjà dans Oraxen : change son nom", n.id());
        }
        Map<Path, byte[]> avant = Meubles.garder(fichiers(n.id()));
        try {
            Meubles.ecrire(n, assets());
            Files.createDirectories(fichierObjet(n.id()).getParent());
            Files.writeString(fichierObjet(n.id()), reglages(n));
            ReloadCommand.reloadItems(Bukkit.getConsoleSender());   // la commande « /oraxen reload », elle, n'agit qu'au tic suivant
            if (!OraxenItems.exists(n.id()) || !OraxenFurniture.isFurniture(n.id())) {
                throw new Texte.Refus("Oraxen ne l'a pas accepté (détail dans la console)");
            }
        } catch (IOException | RuntimeException ex) {
            Meubles.remettre(avant);
            ReloadCommand.reloadItems(Bukkit.getConsoleSender());
            throw ex;
        }
        ReloadCommand.reloadPack(Bukkit.getConsoleSender());
    }

    @Override
    public void oublier(String id) throws IOException {
        for (Path p : fichiers(id)) {
            Files.deleteIfExists(p);
        }
        Files.deleteIfExists(dossier().resolve(".migrated/items/directworld/" + id + ".yml"));   // la copie qu'Oraxen en fait
        ReloadCommand.reloadItems(Bukkit.getConsoleSender());
        ReloadCommand.reloadPack(Bukkit.getConsoleSender());
    }

    /**
     * Affichage HEAD : Oraxen met l'objet au centre de la case, sans le coucher ni le décaler, et l'échelle vient du modèle.
     * (Avec NONE et « scale », il descendrait les barrières dans le sol.)
     */
    private static String reglages(Nouveau n) {
        YamlConfiguration y = new YamlConfiguration();
        ConfigurationSection o = y.createSection(n.id());
        o.set("name", MiniMessage.miniMessage().escapeTags(n.nom()));
        o.set("material", "PAPER");
        if (n.estLisse()) {
            o.set("components.item_model", n.definition());
        } else {
            o.set("pack.generate_model", false);
            o.set("pack.model", "directworld:item/" + n.id());
        }
        ConfigurationSection f = o.createSection("mechanics.furniture");
        f.set("type", "DISPLAY_ENTITY");
        for (String[] s : new String[][]{{"floor", "sol"}, {"wall", "mur"}, {"roof", "plafond"}}) {
            f.set("limited_placing." + s[0], n.pose().equals(s[1]));
        }
        f.set("properties.display_transform", "HEAD");
        f.set("properties.translation", texte(n.deplacement(), 1));
        // Oraxen compte la profondeur à l'envers du monde (voir tourner)
        f.set(n.solide() ? "barriers" : "hitboxes", n.cases().stream()
                .map(c -> c[0] + "," + c[1] + "," + -c[2] + (n.solide() ? "" : " 1.0,1.0")).toList());
        switch (n.clic()) {
            // le siège est un porte-armure posé au sol de la case : on y est assis 1,975 bloc plus haut
            case "asseoir" -> f.set("seats", n.sieges().stream()
                    .map(s -> texte(new float[]{s[0], s[1] + 0.5f - 1.975f, s[2]}, -1)).toList());
            case "coffre" -> {
                f.set("storage.type", "STORAGE");
                f.set("storage.rows", n.rangees());
                f.set("storage.title", MiniMessage.miniMessage().escapeTags(n.nom()));
            }
            case "commande" -> f.set("events", List.of(Map.of("trigger", "CLICK", "type", "BOTH", "actions",
                    List.of(Map.of("command", n.commande().replaceFirst("^/", ""), "executor", "PLAYER")))));
            default -> {
            }
        }
        return y.saveToString();
    }

    private static String texte(float[] v, int sensZ) {
        return String.format(java.util.Locale.ROOT, "%.4f,%.4f,%.4f", v[0], v[1], v[2] * sensZ);
    }
}
