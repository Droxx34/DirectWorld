package fr.directworld.meubles;

import fr.directworld.Texte;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.text.Normalizer;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Deque;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;
import java.util.stream.Stream;
import net.kyori.adventure.text.minimessage.MiniMessage;
import net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer;
import net.momirealms.craftengine.bukkit.api.CraftEngineFurniture;
import net.momirealms.craftengine.bukkit.api.CraftEngineItems;
import net.momirealms.craftengine.bukkit.api.event.FurnitureBreakEvent;
import net.momirealms.craftengine.bukkit.api.event.FurniturePlaceEvent;
import net.momirealms.craftengine.bukkit.entity.furniture.BukkitFurniture;
import net.momirealms.craftengine.bukkit.entity.furniture.element.ItemDisplayFurnitureElementConfig;
import net.momirealms.craftengine.bukkit.item.BukkitItemDefinition;
import net.momirealms.craftengine.core.entity.furniture.Furniture;
import net.momirealms.craftengine.core.entity.furniture.FurnitureDefinition;
import net.momirealms.craftengine.core.entity.furniture.FurnitureVariant;
import net.momirealms.craftengine.core.entity.furniture.hitbox.FurnitureHitBoxConfig;
import net.momirealms.craftengine.core.entity.player.InteractionHand;
import net.momirealms.craftengine.core.plugin.ReloadOptions;
import net.momirealms.craftengine.core.plugin.gui.category.Category;
import net.momirealms.craftengine.core.plugin.locale.ClientLangData;
import net.momirealms.craftengine.core.util.Key;
import net.momirealms.craftengine.core.world.WorldPosition;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.InvalidConfigurationException;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.Plugin;
import org.bukkit.util.Transformation;
import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;

/**
 * Meubles de CraftEngine (API lue dans la version 26.12.3). Il n'y a pas de barrières : ses boîtes de collision suivent le
 * meuble au pixel. Ceux de DirectWorld s'appellent « directworld:id » chez lui, « id » tout court ici.
 */
public final class CraftEngine implements Meubles {

    private static final String ESPACE = "directworld";
    /** Sous ce débordement, une boîte ne prend pas la case voisine. */
    private static final double MARGE = 0.05;

    private final Plugin nous;
    private final NamespacedKey ou;
    private final Set<String> signales = new TreeSet<>();
    private boolean packPrevu;

    public CraftEngine(Plugin nous) {
        this.nous = nous;
        this.ou = new NamespacedKey(nous, "case");
    }

    @Override
    public String plugin() {
        return "CraftEngine";
    }

    @Override
    public String pack() {
        return "CraftEngine/generated/resource_pack.zip";
    }

    @Override
    public Texte refaire() {
        return Texte.de("{}", "/ce reload pack");
    }

    @Override
    public List<Texte> soucisDuPack() {
        // seulement ces quelques clés : le même fichier peut contenir les accès d'un hébergeur de fichiers
        ConfigurationSection c = YamlConfiguration.loadConfiguration(dossier().resolve("config.yml").toFile()).getConfigurationSection("resource-pack");
        if (c == null) {
            return List.of();
        }
        List<Texte> l = new ArrayList<>();
        if (!c.getBoolean("delivery.send-on-join", true)) {
            l.add(Texte.de("CraftEngine n'envoie pas le pack à la connexion (send-on-join)."));
        }
        if (c.getBoolean("delivery.kick-if-declined", true)) {
            l.add(Texte.de("CraftEngine expulse un joueur qui refuse le pack (kick-if-declined)."));
        }
        ConfigurationSection packs = c.getConfigurationSection("packs");
        if (packs != null && !packs.getKeys(false).isEmpty() && packs.getKeys(false).stream().allMatch(k -> "none".equals(packs.getString(k + ".type")))) {
            l.add(Texte.de("CraftEngine n'a pas d'envoi de pack réglé (type: none)."));
        }
        return l;
    }

    private static Key cle(String id) {
        return id.contains(":") ? Key.of(id) : Key.of(ESPACE, id);
    }

    private static String court(Key k) {
        return k.namespace().equals(ESPACE) ? k.value() : k.toString();
    }

    private static net.momirealms.craftengine.core.plugin.CraftEngine moteur() {
        return net.momirealms.craftengine.core.plugin.CraftEngine.instance();
    }

    // ───────────────────────────── le catalogue

    @Override
    public Collection<Fiche> catalogue() {
        return catalogue(true);
    }

    @Override
    public Collection<Fiche> catalogue(boolean francais) {
        if (!Files.isRegularFile(dossier().resolve("generated/resource_pack.zip"))) {
            refairePack();   // CraftEngine ne fait son premier pack que si on le demande : sans lui, Blender ne voit que des boîtes
        }
        List<Fiche> l = new ArrayList<>();
        for (FurnitureDefinition d : CraftEngineFurniture.loadedFurniture().values()) {
            try {
                l.add(lire(d, true, francais));
            } catch (RuntimeException ex) {
                if (signales.add(d.id().toString())) {
                    nous.getLogger().warning(Texte.de("Meuble « {} » illisible : {}", d.id(), ex).toString());
                }
            }
        }
        l.sort(java.util.Comparator.comparing(Fiche::id));
        return l;
    }

    @Override
    public Fiche fiche(String id) {
        FurnitureDefinition d = CraftEngineFurniture.byId(cle(id));
        return d == null ? null : lire(d, false, true);
    }

    @Override
    public Fiche fiche(String id, boolean francais) {
        FurnitureDefinition d = CraftEngineFurniture.byId(cle(id));
        return d == null ? null : lire(d, true, francais);
    }

    @Override
    public List<String> ids() {
        return CraftEngineFurniture.loadedFurniture().keySet().stream().map(CraftEngine::court).sorted().toList();
    }

    @Override
    public ItemStack objet(String id) {
        FurnitureDefinition d = CraftEngineFurniture.byId(cle(id));
        return d == null ? null : objet(d);
    }

    private static ItemStack objet(FurnitureDefinition d) {
        Key k = d.settings().itemId();
        ItemStack it = k == null ? null : objet(k);
        return it != null ? it : objet(d.id());
    }

    private static ItemStack objet(Key k) {
        BukkitItemDefinition d = CraftEngineItems.byId(k);
        if (d != null) {
            return d.buildBukkitItem();
        }
        Material m = k.isMinecraftNamespace() ? Material.matchMaterial(k.toString()) : null;
        return m == null || !m.isItem() || m.isAir() ? null : new ItemStack(m);
    }

    /** La variante qu'une pose à la main choisirait. */
    private static String variante(BlockFace face) {
        return face == BlockFace.UP ? "ground" : face == BlockFace.DOWN ? "ceiling" : "wall";
    }

    /** « ground_lit » (allumé) tient au même endroit que « ground ». */
    private static BlockFace face(String variante) {
        return variante.startsWith("wall") ? BlockFace.SOUTH : variante.startsWith("ceiling") ? BlockFace.DOWN : BlockFace.UP;
    }

    /** De l'origine d'un meuble tourné à 0 au centre de sa case : elle est au sol, au plafond ou contre le mur. */
    private static Vector3f centre(BlockFace face) {
        return new Vector3f(0, 0.5f * face.getModY(), face.getModY() == 0 ? 0.5f : 0);
    }

    private Fiche lire(FurnitureDefinition d, boolean aspect, boolean francais) {
        ItemStack it = objet(d);
        FurnitureVariant sol = d.getVariant("ground"), mur = d.getVariant("wall"), plafond = d.getVariant("ceiling");
        if (sol == null && mur == null && plafond == null) {
            sol = d.anyVariant();
        }
        Map<String, Vue> vues = new LinkedHashMap<>();
        Map<String, List<int[]>> cases = new LinkedHashMap<>();
        for (Object[] o : new Object[][]{{"sol", sol, BlockFace.UP}, {"mur", mur, BlockFace.SOUTH}, {"plafond", plafond, BlockFace.DOWN}}) {
            if (o[1] instanceof FurnitureVariant v) {
                cases.put((String) o[0], cases(v, (BlockFace) o[2]));
                Vue vue = aspect ? vue(v, 0, centre((BlockFace) o[2]).negate()) : null;
                if (vue != null) {
                    vues.put((String) o[0], vue);
                }
            }
        }
        String modele = vues.isEmpty() ? modele(it) : vues.values().iterator().next().modele();
        return new Fiche(court(d.id()), nom(it, d.id(), francais), d.id().namespace(), modele, it == null ? "minecraft:paper" : it.getType().getKey().toString(),
                new Surfaces(sol != null, mur != null, plafond != null), cases.values().iterator().next(), true, vues, cases);
    }

    /** Les cases que ses boîtes occupent, tourné à 0, comptées comme les barrières d'Oraxen (profondeur à l'envers). */
    private static List<int[]> cases(FurnitureVariant v, BlockFace face) {
        Vector3f c = centre(face);
        WorldPosition la = new WorldPosition(null, 0.5 - c.x, 0.5 - c.y, 0.5 - c.z, 0, 0);
        Set<List<Integer>> l = new LinkedHashSet<>();
        for (FurnitureHitBoxConfig<?> h : v.hitBoxConfigs()) {
            h.prepareBoundingBox(la, b -> {
                for (int x = (int) Math.floor(b.minX + MARGE); x < b.maxX - MARGE; x++) {
                    for (int y = (int) Math.floor(b.minY + MARGE); y < b.maxY - MARGE; y++) {
                        for (int z = (int) Math.floor(b.minZ + MARGE); z < b.maxZ - MARGE; z++) {
                            l.add(List.of(x, y, -z));
                        }
                    }
                }
            }, false);
        }
        return l.stream().map(p -> new int[]{p.get(0), p.get(1), p.get(2)}).toList();
    }

    private static String nom(ItemStack it, Key id, boolean francais) {
        String n = it == null ? "" : PlainTextComponentSerializer.plainText().serialize(it.effectiveName()).strip();
        for (String langue : francais ? List.of("fr_fr", "en_us") : List.of("en_us")) {   // un nom traduit par le pack : ici, on n'en a que la clé
            ClientLangData t = moteur().translationManager().clientLangData().get(langue);
            String s = t == null ? null : t.translations.get(n);
            if (s != null) {
                return s;
            }
        }
        return n.isEmpty() ? id.value() : n;
    }

    // ───────────────────────────── l'aspect

    private static String modele(ItemStack it) {
        if (it == null) {
            return null;
        }
        return it.hasItemMeta() && it.getItemMeta().hasItemModel() ? it.getItemMeta().getItemModel().toString() : it.getType().getKey().toString();
    }

    /**
     * Tout ce que cette variante affiche, depuis « origine » (celle du meuble, ou le centre de sa case). Un texte, un bloc ou un
     * porte-armure n'est pas montré.
     */
    private static Vue vue(FurnitureVariant v, float yaw, Vector3f origine) {
        List<Vue> l = new ArrayList<>();
        for (Object c : v.elementConfigs()) {
            String modele = c instanceof ItemDisplayFurnitureElementConfig e ? modele(objet(e.itemId)) : null;
            if (modele != null) {
                ItemDisplayFurnitureElementConfig e = (ItemDisplayFurnitureElementConfig) c;
                Vector3f p = Furniture.rotateHitboxOffset(yaw, e.position);
                Matrix4f m = new Matrix4f().translate(origine.x + p.x, origine.y + p.y, origine.z - p.z).mul(OraxenVues.affiche(yaw + e.yRot, e.xRot,
                        new Transformation(new Vector3f(e.translation), new Quaternionf(e.rotation), new Vector3f(e.scale), new Quaternionf())));
                l.add(new Vue(modele, e.displayContext.name().toLowerCase(Locale.ROOT).replace("_person_", "person_").replace("_hand", "hand"),
                        m.get(new float[16]), null));
            }
        }
        return l.isEmpty() ? null : l.size() == 1 ? l.get(0) : new Vue(l.get(0).modele(), l.get(0).contexte(), l.get(0).matrice(), l.subList(1, l.size()));
    }

    @Override
    public Vue vue(Entity e) {
        BukkitFurniture f = CraftEngineFurniture.getLoadedFurnitureByMetaEntity(e);
        return f == null ? null : vue(f.currentVariant(), f.location().getYaw(), new Vector3f());
    }

    // ───────────────────────────── en jeu

    @Override
    public String id(Entity e) {
        BukkitFurniture f = CraftEngineFurniture.isFurniture(e) ? CraftEngineFurniture.getLoadedFurnitureByMetaEntity(e) : null;
        return f == null ? null : court(f.config.id());
    }

    @Override
    public Block racine(Entity e) {
        int[] c = e.getPersistentDataContainer().get(ou, PersistentDataType.INTEGER_ARRAY);
        if (c != null && c.length == 3) {
            return e.getWorld().getBlockAt(c[0], c[1], c[2]);
        }
        BukkitFurniture f = CraftEngineFurniture.getLoadedFurnitureByMetaEntity(e);
        BlockFace face = f == null ? BlockFace.UP : face(f.currentVariant().name());
        // posé à la main, il est juste contre son support : un rien vers l'intérieur de la case
        double a = Math.toRadians(e.getYaw());
        return (face.getModY() == 0 ? e.getLocation().add(-Math.sin(a) * 0.01, 0, Math.cos(a) * 0.01)
                : e.getLocation().add(0, face.getModY() * 0.01, 0)).getBlock();
    }

    @Override
    public List<Block> occupees(Entity e) {
        BukkitFurniture f = CraftEngineFurniture.getLoadedFurnitureByMetaEntity(e);
        if (f == null) {
            return List.of();
        }
        Block r = racine(e);
        return cases(f.currentVariant(), face(f.currentVariant().name())).stream().map(o -> Meubles.tourner(o, e.getYaw()))
                .map(o -> r.getRelative(o[0], o[1], o[2])).toList();
    }

    @Override
    public Entity poser(String id, Location c, float yaw, BlockFace face, Vector3f decalage) {
        FurnitureDefinition d = CraftEngineFurniture.byId(cle(id));
        if (d == null) {
            return null;
        }
        String v = d.getVariant(variante(face)) != null ? variante(face) : d.anyVariantName();
        Location la = c.getBlock().getLocation().add(0.5 - 0.5 * face.getModX(), 0.5 - 0.5 * face.getModY(), 0.5 - 0.5 * face.getModZ())
                .add(decalage.x, decalage.y, decalage.z);
        la.setYaw(yaw);
        la.setPitch(0);
        BukkitFurniture f = CraftEngineFurniture.place(la, d, v, false);
        Entity e = f == null ? null : f.bukkitEntity();
        if (e != null) {
            e.getPersistentDataContainer().set(ou, PersistentDataType.INTEGER_ARRAY, new int[]{c.getBlockX(), c.getBlockY(), c.getBlockZ()});
        }
        return e;
    }

    /** CraftEngineFurniture.place n'envoie pas cet évènement : CraftEngine ne le fait que pour une pose à la main. */
    @Override
    public boolean annoncer(Entity e, Player qui) {
        BukkitFurniture f = CraftEngineFurniture.getLoadedFurnitureByMetaEntity(e);
        return qui == null || f == null || new FurniturePlaceEvent(qui, f, f.location(), InteractionHand.MAIN_HAND).callEvent();
    }

    /** CraftEngine fait tomber lui-même le contenu d'un coffre ou d'une vitrine. */
    @Override
    public boolean retirer(Entity e, Player qui) {
        BukkitFurniture f = CraftEngineFurniture.getLoadedFurnitureByMetaEntity(e);
        if (f == null || qui != null && !new FurnitureBreakEvent(qui, f).callEvent()) {
            return false;
        }
        return CraftEngineFurniture.remove(e, false, false);
    }

    // ───────────────────────────── meubles créés dans Blender : un petit pack à nous dans « resources »

    private static Path dossier() {
        return Bukkit.getPluginsFolder().toPath().resolve("CraftEngine");
    }

    private static Path reglages(String id) {
        return dossier().resolve("resources/" + ESPACE + "/configuration/" + id + ".yml");
    }

    private static Path assets() {
        return dossier().resolve("resources/" + ESPACE + "/resourcepack/assets/" + ESPACE);
    }

    private static List<Path> fichiers(String id) {
        return Meubles.fichiers(reglages(id), assets(), id);
    }

    @Override
    public boolean ajoute(String id) {
        return !id.contains(":") && Files.isRegularFile(reglages(id));
    }

    @Override
    public long ajouteLe(String id) {
        return reglages(id).toFile().lastModified();
    }

    @Override
    public void ajouter(Nouveau n) throws IOException {
        attendre();
        List<Path> touches = new ArrayList<>(fichiers(n.id()));
        touches.add(menu());
        Map<Path, byte[]> avant = Meubles.garder(touches);
        try {
            Path carte = dossier().resolve("resources/" + ESPACE + "/pack.yml");
            if (!Files.exists(carte)) {
                Files.createDirectories(carte.getParent());
                Files.writeString(carte, "author: DirectWorld\nversion: 1.0\ndescription: Furniture made in Blender\nnamespace: " + ESPACE + "\n");
            }
            Meubles.ecrire(n, assets());
            Files.createDirectories(reglages(n.id()).getParent());
            List<String> c = n.categorie();
            String range = c == null ? ESPACE + ":autres" : deja(c);
            if (range == null) {
                range = ESPACE + ":" + simple(c.get(0));
            }
            Files.writeString(reglages(n.id()), yaml(n, range));
            ecrireMenu(range, c == null ? "DirectWorld" : c.get(Texte.francais(null) ? 0 : 1));
            relire();
            if (CraftEngineFurniture.byId(cle(n.id())) == null || objet(n.id()) == null) {
                throw new Texte.Refus("CraftEngine ne l'a pas accepté (détail dans la console)");
            }
        } catch (IOException | RuntimeException ex) {
            Meubles.remettre(avant);
            relire();
            throw ex;
        }
        refairePack();
    }

    @Override
    public void oublier(String id) throws IOException {
        attendre();
        for (Path p : fichiers(id)) {
            Files.deleteIfExists(p);
        }
        ecrireMenu("", "");
        relire();
        refairePack();
    }

    // ───────────────────────────── sa place dans le menu « /ce »

    /** Aucun meuble ne peut s'appeler ainsi : un identifiant n'a pas de point. */
    private static Path menu() {
        return dossier().resolve("resources/" + ESPACE + "/configuration/menu.categories.yml");
    }

    /** « Salle de bain » → « salledebain » : sans accents, couleurs, espaces ni pluriel. */
    private static String simple(String nom) {
        String s = Normalizer.normalize(nom.replaceAll("<[^>]*>", ""), Normalizer.Form.NFD).toLowerCase(Locale.ROOT).replaceAll("[^a-z0-9]", "").replaceAll("s$", "");
        return s.isEmpty() ? "autres" : s;
    }

    /** La catégorie du serveur qui porte déjà ce nom, en français ou en anglais, parmi celles que l'on peut ouvrir dans le menu ; ou null. */
    private static String deja(List<String> noms) {
        Set<String> voulus = new TreeSet<>(noms.stream().map(CraftEngine::simple).toList()), vues = new TreeSet<>();
        Deque<Category> reste = new ArrayDeque<>(moteur().itemBrowserManager().categories());
        while (!reste.isEmpty()) {
            Category c = reste.poll();
            if (!vues.add(c.id().toString())) {
                continue;
            }
            if (!c.id().namespace().equals(ESPACE) && (voulus.contains(simple(c.displayName())) || voulus.contains(simple(c.id().value().replaceAll(".*[/.]", ""))))) {
                return c.id().toString();
            }
            c.members().stream().filter(m -> m.startsWith("#")).forEach(m -> moteur().itemBrowserManager().byId(Key.of(m.substring(1))).ifPresent(reste::add));
        }
        return null;
    }

    /** Nos catégories encore utilisées, chacune avec un de ses meubles pour image ; une nouvelle s'appelle « nom ». */
    private static void ecrireMenu(String nouvelle, String nom) throws IOException {
        Map<String, String> images = new TreeMap<>();
        try (Stream<Path> l = Files.list(menu().getParent())) {
            for (Path p : l.filter(p -> p.toString().endsWith(".yml") && !p.equals(menu())).sorted().toList()) {
                ConfigurationSection objets = lireYaml(p).getConfigurationSection("items");
                for (String id : objets == null ? Set.<String>of() : objets.getKeys(false)) {
                    String c = objets.getString(id + "\ncategory", "");
                    if (c.startsWith(ESPACE + ":")) {
                        images.putIfAbsent(c, id);
                    }
                }
            }
        }
        if (images.isEmpty()) {
            Files.deleteIfExists(menu());
            return;
        }
        YamlConfiguration avant = lireYaml(menu()), f = new YamlConfiguration();
        f.options().pathSeparator('\n');
        images.forEach((c, id) -> {
            String n = avant.getString("categories\n" + c + "\nname", "<!i><white>" + (c.equals(nouvelle) ? nom : c.substring(ESPACE.length() + 1)));
            f.createSection("categories\n" + c, Map.of("name", n, "icon", id, "priority", 100));
        });
        Files.writeString(menu(), f.saveToString());
    }

    private static YamlConfiguration lireYaml(Path p) {
        YamlConfiguration y = new YamlConfiguration();
        y.options().pathSeparator('\n');   // un nom d'objet peut contenir un point
        try {
            y.load(p.toFile());
        } catch (IOException | InvalidConfigurationException ex) {
            return y;   // absent ou abîmé : on fait sans
        }
        return y;
    }

    /** CraftEngine ne relit rien pendant qu'il refait son pack : quelques secondes au plus. */
    private static void attendre() throws IOException {
        for (int i = 0; moteur().resourceOperations().isBusy(); i++) {
            if (i == 100) {
                throw new Texte.Refus("CraftEngine refait son pack, réessaie dans un instant");
            }
            try {
                Thread.sleep(50);
            } catch (InterruptedException ex) {
                Thread.currentThread().interrupt();
                throw new Texte.Refus("interrompu");
            }
        }
    }

    /** Comme « /ce reload config », mais tout de suite : la commande, elle, finit plus tard. */
    private static void relire() throws IOException {
        if (!moteur().reloadPlugin(ReloadOptions.builder().asyncExecutor(Runnable::run).syncExecutor(Runnable::run).callEvent(true).build()).join().success()) {
            throw new Texte.Refus("CraftEngine n'a pas pu relire ses meubles (détail dans la console)");
        }
    }

    /** Le pack se refait et part aux joueurs, une seule fois si plusieurs meubles arrivent d'affilée. */
    private void refairePack() {
        if (!packPrevu && nous.isEnabled()) {
            packPrevu = true;
            Bukkit.getScheduler().runTaskLater(nous, () -> {
                packPrevu = false;
                if (moteur().resourceOperations().isBusy()) {
                    refairePack();
                } else {
                    Bukkit.dispatchCommand(Bukkit.getConsoleSender(), "craftengine reload pack");
                }
            }, 40);
        }
    }

    /** L'affichage HEAD met l'objet au centre de la case, sans le coucher ni le décaler ; l'échelle vient du modèle. */
    private static String yaml(Nouveau n, String categorie) {
        String id = ESPACE + ":" + n.id(), nom = MiniMessage.miniMessage().escapeTags(n.nom());
        BlockFace face = switch (n.pose()) {
            case "mur" -> BlockFace.SOUTH;
            case "plafond" -> BlockFace.DOWN;
            default -> BlockFace.UP;
        };
        Vector3f c = centre(face);
        Map<String, Object> element = new LinkedHashMap<>(), meuble = new LinkedHashMap<>(), variante = new LinkedHashMap<>(), y = new LinkedHashMap<>();
        element.put("type", "item_display");
        element.put("item", id);
        element.put("display_transform", "head");
        element.put("position", texte(c.x, c.y, c.z));
        element.put("translation", texte(n.deplacement()[0], n.deplacement()[1], n.deplacement()[2]));
        variante.put("loot_spawn_offset", texte(c.x, c.y, c.z));
        variante.put("elements", List.of(element));
        variante.put("hitboxes", boites(n, c));
        meuble.put("settings", Map.of("item", id, "hit_times", 3, "sounds",
                Map.of("break", "minecraft:block.wood.break", "place", "minecraft:block.wood.place", "hit", "minecraft:block.wood.hit")));
        meuble.put("variants", Map.of(variante(face), variante));
        meuble.put("loot", Map.of("pools", List.of(Map.of("rolls", 1, "entries", List.of(Map.of("type", "furniture_item", "item", id))))));
        switch (n.clic()) {
            // le joueur assis a les pieds 0,6 bloc sous le siège
            case "asseoir" -> meuble.put("behaviors", List.of(Map.of("type", "seat", "seats", n.sieges().stream()
                    .map(s -> texte(c.x - s[0], c.y + s[1] - 0.6f, c.z + s[2]) + " 0").toList())));
            case "coffre" -> meuble.put("behaviors", List.of(Map.of("type", "simple_storage_furniture", "rows", n.rangees(), "title", nom)));
            case "commande" -> meuble.put("events", List.of(Map.of("on", "right_click", "functions", List.of(Map.of("type", "command", "as_player", true,
                    "command", n.commande().replaceFirst("^/", "").replace("<player>", "<arg:player.name>")), Map.of("type", "update_interaction_tick")))));
            default -> {
            }
        }
        y.put("material", "paper");
        y.put("category", categorie);
        y.put("data", Map.of("item_name", "<!i>" + nom));
        y.put(n.estLisse() ? "item_model" : "model", n.estLisse() ? n.definition() : ESPACE + ":item/" + n.id());
        y.put("behavior", Map.of("type", "furniture_item", "furniture", meuble, "rules",
                Map.of(variante(face), Map.of("rotation", n.solide() && n.cases().size() > 1 ? "four" : "eight", "alignment", "center"))));
        YamlConfiguration f = new YamlConfiguration();
        f.options().pathSeparator('\n');   // un nom d'objet peut contenir un point
        f.createSection("items").set(id, y);
        return f.saveToString();
    }

    /** Solide : une boîte pleine par case, ou pour deux cases l'une sur l'autre. Sinon : une zone de clic, que l'on traverse. */
    private static List<Map<String, Object>> boites(Nouveau n, Vector3f c) {
        List<Map<String, Object>> l = new ArrayList<>();
        Set<List<Integer>> reste = new TreeSet<>(java.util.Comparator.<List<Integer>>comparingInt(p -> p.get(1)).thenComparingInt(p -> p.get(0)).thenComparingInt(p -> p.get(2)));
        n.cases().forEach(p -> reste.add(List.of(p[0], p[1], p[2])));
        while (!reste.isEmpty()) {
            List<Integer> p = reste.iterator().next();
            reste.remove(p);
            Map<String, Object> b = new LinkedHashMap<>();
            b.put("type", n.solide() ? "shulker" : "interaction");
            b.put("position", texte(c.x - p.get(0), c.y + p.get(1) - 0.5f, c.z + p.get(2)));
            b.put("blocks_building", n.solide());
            if (n.solide()) {
                b.put("peek", reste.remove(List.of(p.get(0), p.get(1) + 1, p.get(2))) ? 100 : 0);
            }
            l.add(b);
        }
        return l;
    }

    private static String texte(float x, float y, float z) {
        return String.format(Locale.ROOT, "%.4f,%.4f,%.4f", x, y, z);
    }
}
