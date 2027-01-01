package fr.directworld;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import fr.directworld.Plan.Place;
import fr.directworld.Registre.Fait;
import fr.directworld.meubles.CraftEngine;
import fr.directworld.meubles.Meubles;
import fr.directworld.meubles.Nouveau;
import fr.directworld.meubles.Oraxen;
import java.io.IOException;
import java.io.OutputStreamWriter;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Stream;
import java.util.zip.GZIPOutputStream;
import org.bukkit.Bukkit;
import org.bukkit.ChunkSnapshot;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Tag;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.block.data.BlockData;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.ArmorStand;
import org.bukkit.entity.Entity;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.LivingEntity;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitTask;
import org.bukkit.util.BoundingBox;
import org.joml.Vector3f;

/**
 * Aménager une zone depuis Blender avec les meubles du serveur. Fichiers, dans plugins/DirectWorld/ :
 * <pre>
 * /directworld exporter &lt;nom&gt; : zones/&lt;nom&gt;.json.gz (blocs, meubles en place, catalogue), lu par Blender
 * /directworld poser &lt;nom&gt;    : lit plans/&lt;nom&gt;.json ; remplace la pose d'avant du même nom
 * /directworld annuler [nom]  : retire ce qui vient de ce plan, même après un redémarrage (poses/ et blocs/)
 * /directworld ajouter &lt;id&gt;   : met au catalogue du serveur le meuble nouveaux/&lt;id&gt;.json, créé dans Blender
 * /directworld retirer &lt;id&gt;   : l'enlève du catalogue
 * /directworld recevoir &lt;id&gt;  : ajouter puis donner, d'un clic sur le message qui annonce un meuble arrivé de Blender
 * /directworld verifier      : ce qui empêche que ça marche, et quoi faire
 * /directworld donner &lt;id&gt; [joueur] [nombre] : met un meuble dans l'inventaire, pour le poser à la main
 * </pre>
 * Tout marche aussi depuis la console ; l'export y prend un monde et deux coins à la place de la sélection de WorldEdit.
 */
public final class DirectWorld extends JavaPlugin {

    private static final int MAX_TRONCONS = 400, PAR_TIC = 20;
    /** Jusqu'où chercher le meuble qui bloque une case : le plus grand fait 6 blocs. */
    private static final int PORTEE = 7;
    private static final long MAX_VOLUME = 4_000_000;
    /** Les mêmes, en anglais, dans le même ordre : les deux marchent pour tout le monde. */
    private static final List<String> ACTIONS_EN = List.of("export", "place", "undo", "add", "remove", "give", "get", "list", "check");
    private static final List<String> ACTIONS = List.of("exporter", "poser", "annuler", "ajouter", "retirer", "donner", "recevoir", "liste", "verifier");

    /** Marque sur l'entité : le nom du plan qui l'a posée. */
    private NamespacedKey marque;
    private Meubles meubles;
    /** Un seul export, une seule pose à la fois. */
    private boolean occupe;
    /** nouveaux/ : ce qui a déjà été annoncé, ce qui vient d'arriver (et depuis combien de passages), ce qui est au catalogue. */
    private final Map<String, String> annonces = new HashMap<>();
    private final Map<String, String> ajoutes = new HashMap<>();
    private final Map<String, Integer> attente = new HashMap<>();

    @Override
    public void onEnable() {
        marque = new NamespacedKey(this, "plan");
        meubles = trouver();
        if (meubles == null) {
            getLogger().warning(Texte.de("Aucun plugin de meubles reconnu (CraftEngine ou Oraxen) : seuls les murs et les passages se posent.").toString());
        } else {
            getLogger().info(Texte.de("Meubles : {}.", meubles.plugin()).toString());
            noms("nouveaux").forEach(n -> annonces.put(n, marque("nouveaux", n)));
            getServer().getScheduler().runTaskTimer(this, this::guetter, 60, 60);
            getServer().getScheduler().runTaskLater(this, () -> rattraper(5), 200);
        }
    }

    /** Un plugin de meubles par serveur ; inscrire ici les nouveaux adaptateurs. */
    private Meubles trouver() {
        if (getServer().getPluginManager().isPluginEnabled("Oraxen")) {
            return new Oraxen();
        }
        return getServer().getPluginManager().isPluginEnabled("CraftEngine") ? new CraftEngine(this) : null;
    }

    // ───────────────────────────── commande

    @Override
    public boolean onCommand(CommandSender qui, Command c, String label, String[] a) {
        String quoi = a.length == 0 ? "" : action(a[0]);
        String nom = a.length < 2 ? null : a[1].toLowerCase(Locale.ROOT);
        if (!ACTIONS.contains(quoi) || nom == null && !quoi.equals("annuler") && !quoi.equals("liste") && !quoi.equals("verifier")) {
            dire(qui, "<gold>", "Aménager depuis Blender");
            dire(qui, "<white>", "/directworld exporter appart_12 <gray>: sort la zone choisie avec WorldEdit (//wand)");
            dire(qui, "<white>", "/directworld poser appart_12 <gray>: pose ce que tu as placé dans Blender");
            dire(qui, "<white>", "/directworld annuler appart_12 <gray>: retire tout et remet les blocs d'avant");
            dire(qui, "<white>", "/directworld ajouter borne <gray>: ajoute au serveur le meuble créé dans Blender");
            dire(qui, "<white>", "/directworld retirer borne <gray>: l'enlève du serveur");
            dire(qui, "<white>", "/directworld donner borne <gray>: te le met dans l'inventaire ; ensuite, au choix : joueur, nombre");
            dire(qui, "<white>", "/directworld recevoir borne <gray>: l'ajoute au serveur et te le donne, en une fois");
            dire(qui, "<white>", "/directworld liste <gray>: les zones, les plans et les poses");
            dire(qui, "<white>", "/directworld verifier <gray>: cherche ce qui ne va pas, et dit quoi faire");
            return true;
        }
        if (!permis(qui, quoi)) {
            refus(qui, "Tu n'as pas le droit de faire ça.");
            return true;
        }
        if (quoi.equals("donner")) {
            donner(qui, a);
            return true;
        }
        if (nom != null && !nom.matches("[a-z0-9_-]{1,40}")) {
            refus(qui, "Nom refusé : lettres sans accent, chiffres, « _ » et « - », 40 au plus.");
            return true;
        }
        if (quoi.equals("liste")) {
            for (String[] d : new String[][]{{"zones", "Zones exportées"}, {"plans", "Plans reçus de Blender"}, {"poses", "Posés en jeu"},
                {"nouveaux", "Meubles créés dans Blender"}}) {
                List<String> l = noms(d[0]);
                dire(qui, "<gold>", "{} <gray>: {}", Texte.de(d[1]), l.isEmpty() ? Texte.de("rien") : String.join(", ", l));
            }
            return true;
        }
        if (quoi.equals("verifier")) {
            Verif.montrer(qui, getDataFolder().toPath(), getPluginMeta().getVersion(), meubles,
                    noms("nouveaux").stream().filter(n -> meubles != null && !meubles.ajoute(n)).toList());
            return true;
        }
        if (occupe) {
            refus(qui, "Un export ou une pose est déjà en cours, réessaie dans un instant.");
            return true;
        }
        switch (quoi) {
            case "exporter" -> {
                Zone z = zone(qui, a);
                if (z != null) {
                    exporter(qui, nom, z);
                }
            }
            case "poser" -> poser(qui, nom);
            case "ajouter" -> ajouter(qui, nom, false);
            case "recevoir" -> recevoir(qui, nom, a.length > 2);
            case "retirer" -> retirer(qui, nom);
            default -> annuler(qui, nom);
        }
        return true;
    }

    /** Le nom français d'une action, écrite en français ou en anglais. */
    private static String action(String s) {
        s = s.toLowerCase(Locale.ROOT);
        int i = ACTIONS_EN.indexOf(s);
        return i < 0 ? s : ACTIONS.get(i);
    }

    /** « directworld.donner » suffit pour recevoir un meuble ; tout le reste demande « directworld.admin ». */
    private static boolean permis(CommandSender qui, String quoi) {
        return qui.hasPermission("directworld.admin") || quoi.equals("donner") && qui.hasPermission("directworld.donner");
    }

    private void donner(CommandSender qui, String[] a) {
        Player j = a.length > 2 ? Bukkit.getPlayerExact(a[2]) : qui instanceof Player p ? p : null;
        if (j == null) {
            if (a.length > 2) {
                refus(qui, "« {} » n'est pas en ligne.", a[2].replace("<", ""));
            } else {
                refus(qui, "À écrire : /directworld donner <id> <joueur> [nombre]");
            }
            return;
        }
        ItemStack it = meubles == null ? null : meubles.objet(a[1]);
        if (it == null) {
            refus(qui, meubles == null ? "Aucun plugin de meubles sur ce serveur."
                    : noms("nouveaux").contains(a[1]) ? "Il est encore à ajouter : /directworld ajouter {}"
                    : "Aucun meuble « {} » : commence à l'écrire, puis touche Tab.", a[1].replace("<", ""));
            return;
        }
        int n = a.length < 4 ? 1 : a[3].matches("[0-9]{1,3}") ? Integer.parseInt(a[3]) : 0;
        if (n < 1 || n > 64) {
            refus(qui, "Nombre : de 1 à 64.");
            return;
        }
        for (int reste = n; reste > 0; reste -= it.getMaxStackSize()) {
            ItemStack p = it.clone();
            p.setAmount(Math.min(reste, it.getMaxStackSize()));
            for (ItemStack trop : j.getInventory().addItem(p).values()) {   // inventaire plein : à ses pieds, pour lui seul
                j.getWorld().dropItem(j.getLocation(), trop, e -> e.setOwner(j.getUniqueId()));
            }
        }
        getLogger().info(Texte.de("Meuble « {} » x{} donné à {} par {}.", a[1], n, j.getName(), qui.getName()).toString());
        ok(qui, j.equals(qui) ? "« {} » x{} : dans ton inventaire. <gray>Pose-le d'un clic droit." : "« {} » x{} donné à {}.", a[1], n, j.getName());
    }

    private Zone zone(CommandSender qui, String[] a) {
        if (a.length == 9) {
            World w = Bukkit.getWorld(a[2]);
            int[] c = new int[6];
            try {
                for (int i = 0; i < 6; i++) {
                    c[i] = Integer.parseInt(a[i + 3]);
                }
            } catch (NumberFormatException e) {
                w = null;
            }
            if (w != null) {
                return Zone.boite(w, c);
            }
        }
        Zone z = a.length == 2 && qui instanceof Player j ? Zone.choisie(j) : null;
        if (z == null) {
            refus(qui, qui instanceof Player && a.length == 2 ? "Choisis d'abord une zone avec WorldEdit : //wand, puis les deux coins."
                    : "À écrire : /directworld exporter <nom> <monde> <x y z> <x y z>");
        }
        return z;
    }

    @Override
    public List<String> onTabComplete(CommandSender qui, Command c, String label, String[] a) {
        if (a.length == 1) {
            return (Texte.francais(qui) ? ACTIONS : ACTIONS_EN).stream()
                    .filter(s -> s.startsWith(a[0].toLowerCase(Locale.ROOT)) && permis(qui, action(s))).toList();
        }
        String quoi = action(a[0]);
        if (quoi.equals("donner")) {   // les meubles créés dans Blender d'abord ; null : les joueurs en ligne
            return a.length == 3 ? null : a.length != 2 || meubles == null ? List.of() : meubles.ids().stream()
                    .filter(s -> s.toLowerCase(Locale.ROOT).startsWith(a[1].toLowerCase(Locale.ROOT)))
                    .sorted(Comparator.comparing((String s) -> !meubles.ajoute(s))).toList();
        }
        if (!permis(qui, quoi)) {
            return List.of();
        }
        String d = a.length != 2 ? "" : switch (quoi) {
            case "exporter" -> "zones";
            case "poser" -> "plans";
            case "annuler" -> "poses";
            case "ajouter", "retirer", "recevoir" -> "nouveaux";
            default -> "";
        };
        return d.isEmpty() ? List.of() : noms(d).stream().filter(n -> n.startsWith(a[1].toLowerCase(Locale.ROOT))).toList();
    }

    private static void dire(CommandSender qui, String couleur, String modele, Object... valeurs) {
        Texte.de(modele, valeurs).dire(qui, couleur);
    }

    private static void ok(CommandSender qui, String modele, Object... valeurs) {
        dire(qui, "<green>", modele, valeurs);
    }

    private static void refus(CommandSender qui, String modele, Object... valeurs) {
        dire(qui, "<red>", modele, valeurs);
    }

    // ───────────────────────────── fichiers

    private Path fichier(String quoi, String nom) {
        return getDataFolder().toPath().resolve(quoi).resolve(nom + (quoi.equals("zones") ? ".json.gz" : ".json"));
    }

    /** Noms des fichiers d'un dossier, le plus récent en premier. */
    private List<String> noms(String quoi) {
        try (Stream<Path> s = Files.list(getDataFolder().toPath().resolve(quoi))) {
            return s.filter(p -> p.getFileName().toString().matches("[a-z0-9_-]{1,40}\\.json(\\.gz)?"))
                    .sorted(Comparator.comparingLong((Path p) -> p.toFile().lastModified()).reversed())
                    .map(p -> p.getFileName().toString().replaceAll("\\.json(\\.gz)?$", "")).toList();
        } catch (IOException e) {
            return List.of();   // dossier pas encore créé
        }
    }

    /** Écrit à côté, puis remplace : jamais de fichier à moitié écrit. */
    private static void ecrire(Path f, boolean gz, Object o) throws IOException {
        Files.createDirectories(f.getParent());
        Path t = f.resolveSibling(f.getFileName() + ".tmp");
        try (Writer w = new OutputStreamWriter(gz ? new GZIPOutputStream(Files.newOutputStream(t)) : Files.newOutputStream(t),
                StandardCharsets.UTF_8)) {
            Plan.GSON.toJson(o, w);
        }
        Files.move(t, f, StandardCopyOption.REPLACE_EXISTING);
    }

    private Plan pose(String nom) throws IOException {
        Path f = fichier("poses", nom);
        return Files.isRegularFile(f) ? Plan.lire(Files.readString(f)) : null;
    }

    private boolean noter(String nom, Plan pose) {
        try {
            ecrire(fichier("poses", nom), false, pose);
            return true;
        } catch (IOException ex) {
            getLogger().warning(Texte.de("Pose « {} » : fichier d'annulation : {}", nom, ex).toString());
            return false;
        }
    }

    /** Les blocs changés par la pose de ce nom (vide s'il n'y en a pas). */
    private Map<Case, Fait> faits(String nom, World w) throws IOException {
        Path f = fichier("blocs", nom);
        if (w == null || !Files.isRegularFile(f)) {
            return new LinkedHashMap<>();
        }
        Registre r;
        try {
            r = Plan.GSON.fromJson(Files.readString(f), Registre.class);
        } catch (com.google.gson.JsonParseException ex) {
            r = null;
        }
        if (r == null) {
            throw new Texte.Refus("fichier d'annulation des blocs illisible");
        }
        Map<Case, Fait> l = r.faits();
        if (!l.isEmpty() && !w.getName().equals(r.monde)) {
            throw new Texte.Refus("la pose d'avant est dans un autre monde (« {} »)", r.monde);
        }
        return l;
    }

    private boolean noterBlocs(String nom, World w, Map<Case, Fait> faits) {
        try {
            if (faits.isEmpty()) {
                Files.deleteIfExists(fichier("blocs", nom));
            } else {
                ecrire(fichier("blocs", nom), false, Registre.de(w.getName(), faits));
            }
            return true;
        } catch (IOException ex) {
            getLogger().warning(Texte.de("Pose « {} » : fichier d'annulation des blocs : {}", nom, ex).toString());
            return false;
        }
    }

    // ───────────────────────────── tronçons : chargés, entités comprises, le temps d'une opération

    private static long cle(int bx, int bz) {
        return ((long) (bz >> 4) << 32) | ((bx >> 4) & 0xFFFFFFFFL);
    }

    private void avecTroncons(CommandSender qui, World w, Set<Long> cles, Runnable suite) {
        if (cles.size() > MAX_TRONCONS) {
            refus(qui, "Zone trop étendue : découpe-la en plusieurs.");
            return;
        }
        occupe = true;
        boolean[] fini = {false};
        int[] tours = {0}, tenus = {0};
        for (long k : cles) {
            int x = (int) k, z = (int) (k >> 32);
            w.getChunkAtAsync(x, z).thenAccept(c -> Bukkit.getScheduler().runTask(this, () -> {
                if (!fini[0]) {
                    w.addPluginChunkTicket(x, z, this);
                    tenus[0]++;
                }
            }));
        }
        BukkitTask[] t = new BukkitTask[1];
        t[0] = Bukkit.getScheduler().runTaskTimer(this, () -> {
            boolean pret = tenus[0] == cles.size();
            for (long k : cles) {
                int x = (int) k, z = (int) (k >> 32);
                pret &= w.isChunkLoaded(x, z) && w.getChunkAt(x, z).isEntitiesLoaded();
            }
            if (!pret && ++tours[0] < 150) {
                return;
            }
            t[0].cancel();
            fini[0] = true;
            if (!pret) {
                liberer(w, cles);
                refus(qui, "Cette partie de la carte ne s'est pas chargée, réessaie.");
                return;
            }
            try {
                suite.run();
            } catch (RuntimeException ex) {
                liberer(w, cles);
                getLogger().log(java.util.logging.Level.WARNING, Texte.de("Opération arrêtée").toString(), ex);
                refus(qui, "Ça n'a pas marché (détail dans la console).");
            }
        }, 1L, 2L);
    }

    private void liberer(World w, Set<Long> cles) {
        occupe = false;
        for (long k : cles) {
            w.removePluginChunkTicket((int) k, (int) (k >> 32), this);
        }
    }

    // ───────────────────────────── exporter

    private void exporter(CommandSender qui, String nom, Zone zone) {
        World w = zone.monde();
        int[] b = zone.bornes();
        if ((b[3] - b[0] + 1L) * (b[4] - b[1] + 1L) * (b[5] - b[2] + 1L) > MAX_VOLUME) {
            refus(qui, "Zone trop grande : {} millions de blocs au plus.", MAX_VOLUME / 1_000_000);
            return;
        }
        Set<Long> cles = new HashSet<>();
        for (int x = b[0] >> 4; x <= b[3] >> 4; x++) {
            for (int z = b[2] >> 4; z <= b[5] >> 4; z++) {
                cles.add(cle(x << 4, z << 4));
            }
        }
        avecTroncons(qui, w, cles, () -> {
            Map<Case, Fait> faits = Map.of();
            List<Place> avant = List.of();
            try {
                Plan p = pose(nom);
                if (p != null && p.monde.equals(w.getName())) {
                    avant = p.meubles;
                    faits = faits(nom, w);
                }
            } catch (IOException ex) {
                getLogger().warning(Texte.de("Export « {} » : {}", nom, ex).toString());
            }
            // la pose du même nom sera remplacée : la zone montre les blocs d'avant
            Map<Case, BlockData> remis = Murs.sansNous(w, faits);
            JsonObject o = new JsonObject();
            o.addProperty("format", Plan.FORMAT);
            o.addProperty("quand", System.currentTimeMillis());
            o.addProperty("nom", nom);
            o.addProperty("monde", w.getName());
            o.addProperty("minecraft", Bukkit.getMinecraftVersion());
            o.addProperty("source", meubles == null ? "" : meubles.plugin());
            o.addProperty("pack", meubles == null ? null : meubles.pack());
            o.add("boite", Plan.GSON.toJsonTree(b));
            o.add("pose", Plan.GSON.toJsonTree(avant));   // ses meubles seront remplacés : leurs cases comptent comme libres
            o.add("meubles", enPlace(zone, b));
            o.add("catalogue", catalogue(Texte.francais(qui)));
            Map<Long, ChunkSnapshot> photos = new HashMap<>();
            for (long k : cles) {
                photos.put(k, w.getChunkAt((int) k, (int) (k >> 32)).getChunkSnapshot(false, false, false));
            }
            liberer(w, cles);
            occupe = true;   // jusqu'à la fin de l'écriture
            Bukkit.getScheduler().runTaskAsynchronously(this, () -> {
                String erreur = null;
                try {
                    blocs(o, zone, b, photos, remis);
                    ecrire(fichier("zones", nom), true, o);
                } catch (IOException | RuntimeException ex) {
                    erreur = ex.toString();
                }
                String err = erreur;
                Bukkit.getScheduler().runTask(this, () -> {
                    occupe = false;
                    if (err != null) {
                        getLogger().warning(Texte.de("Export « {} » : {}", nom, err).toString());
                        refus(qui, "Export impossible (détail dans la console).");
                        return;
                    }
                    ok(qui, "Zone « {} » exportée : {} x {} x {} blocs, {} meubles en place, {} au catalogue. <gray>Ouvre-la dans Blender.",
                            nom, b[3] - b[0] + 1, b[4] - b[1] + 1, b[5] - b[2] + 1, o.getAsJsonArray("meubles").size(), o.getAsJsonArray("catalogue").size());
                });
            });
        });
    }

    /** palette, solides, libres, vides, et blocs : suites {numéro, nombre, …} dans l'ordre y, z, x. « » : hors de la zone. */
    private static void blocs(JsonObject o, Zone zone, int[] b, Map<Long, ChunkSnapshot> photos, Map<Case, BlockData> remis) {
        Map<String, Integer> palette = new LinkedHashMap<>();
        List<Boolean> solides = new ArrayList<>(), libres = new ArrayList<>(), vides = new ArrayList<>();
        JsonArray suites = new JsonArray();
        int dernier = -1, nombre = 0;
        for (int y = b[1]; y <= b[4]; y++) {
            for (int z = b[2]; z <= b[5]; z++) {
                for (int x = b[0]; x <= b[3]; x++) {
                    BlockData bd = zone.contient(x, y, z) ? photos.get(cle(x, z)).getBlockData(x & 15, y, z & 15) : null;
                    if (bd != null && !remis.isEmpty()) {
                        bd = remis.getOrDefault(new Case(x, y, z), bd);
                    }
                    String s = bd == null ? "" : bd.getAsString();
                    Integer n = palette.get(s);
                    if (n == null) {
                        n = palette.size();
                        palette.put(s, n);
                        solides.add(bd != null && bd.getMaterial().isSolid());
                        libres.add(bd != null && (bd.getMaterial().isAir() || Tag.REPLACEABLE.isTagged(bd.getMaterial())));
                        vides.add(bd != null && bd.getMaterial().isAir());
                    }
                    if (n != dernier) {
                        if (nombre > 0) {
                            suites.add(dernier);
                            suites.add(nombre);
                        }
                        dernier = n;
                        nombre = 0;
                    }
                    nombre++;
                }
            }
        }
        suites.add(dernier);
        suites.add(nombre);
        o.add("palette", Plan.GSON.toJsonTree(palette.keySet()));
        o.add("solides", Plan.GSON.toJsonTree(solides));
        o.add("libres", Plan.GSON.toJsonTree(libres));
        o.add("vides", Plan.GSON.toJsonTree(vides));
        o.add("blocs", suites);
    }

    /** Les meubles déjà posés, tels qu'on les voit : modèle affiché, position et transformation. */
    private JsonArray enPlace(Zone zone, int[] b) {
        JsonArray l = new JsonArray();
        for (Entity e : zone.monde().getNearbyEntities(new BoundingBox(b[0], b[1] - 3, b[2], b[3] + 1, b[4] + 4, b[5] + 1))) {
            String id = meubles == null ? null : meubles.id(e);
            Block r = id == null ? null : meubles.racine(e);
            if (id == null || !zone.contient(r.getX(), r.getY(), r.getZ())) {
                continue;
            }
            JsonObject o = new JsonObject();
            o.addProperty("id", id);
            o.addProperty("plan", e.getPersistentDataContainer().get(marque, PersistentDataType.STRING));
            o.add("case", Plan.GSON.toJsonTree(new int[]{r.getX(), r.getY(), r.getZ()}));
            o.add("position", Plan.GSON.toJsonTree(new double[]{e.getX(), e.getY(), e.getZ()}));
            o.addProperty("yaw", e.getYaw());
            o.addProperty("pitch", e.getPitch());
            List<int[]> cases = meubles.occupees(e).stream().map(x -> new int[]{x.getX(), x.getY(), x.getZ()}).toList();
            if (!cases.isEmpty()) {
                o.add("cases", Plan.GSON.toJsonTree(cases));
            }
            Meubles.Vue v = meubles.vue(e);
            if (v != null) {
                o.add("vue", Plan.GSON.toJsonTree(v));
            }
            l.add(o);
        }
        return l;
    }

    private JsonArray catalogue(boolean francais) {
        JsonArray l = new JsonArray();
        Collection<Meubles.Fiche> fiches = meubles == null ? List.of() : meubles.catalogue(francais);
        for (Meubles.Fiche f : fiches) {
            l.add(Plan.GSON.toJsonTree(f));
        }
        return l;
    }

    // ───────────────────────────── poser

    private void poser(CommandSender qui, String nom) {
        Path f = fichier("plans", nom);
        if (!Files.isRegularFile(f)) {
            refus(qui, "Aucun plan « {} » : envoie-le depuis Blender.", nom);
            return;
        }
        Plan plan, avant;
        World w;
        Map<Case, Fait> faits;
        try {
            plan = Plan.lire(Files.readString(f));
            avant = pose(nom);
            w = Bukkit.getWorld(plan.monde);
            if (w == null) {
                throw new Texte.Refus("le monde « {} » n'est pas chargé", plan.monde);
            }
            if (avant != null && !avant.monde.equals(plan.monde)) {
                throw new Texte.Refus("la pose d'avant est dans un autre monde (« {} ») : annule-la d'abord", avant.monde);
            }
            faits = faits(nom, w);
            for (Place p : plan.meubles) {
                if (meubles == null || meubles.fiche(p.id) == null) {
                    throw new Texte.Refus("le meuble « {} » n'existe pas", p.id);
                }
            }
            Texte non = Murs.refus(plan);
            if (non != null) {
                throw new Texte.Refus(non);
            }
        } catch (IOException ex) {
            refus(qui, "Plan « {} » refusé : {}.", nom, Texte.raison(ex));
            return;
        }
        Map<Case, String> voulus = plan.voulus();
        Set<Long> cles = troncons(plan, faits);
        voulus.keySet().forEach(c -> cles.add(cle(c.x(), c.z())));
        if (avant != null) {
            cles.addAll(troncons(avant, Map.of()));
        }
        avecTroncons(qui, w, cles, () -> poser(qui, nom, w, cles, plan, avant, faits, voulus));
    }

    private static Set<Long> troncons(Plan p, Map<Case, Fait> faits) {
        Set<Long> s = new HashSet<>();
        p.meubles.forEach(m -> s.add(cle(m.x, m.z)));
        faits.keySet().forEach(c -> s.add(cle(c.x(), c.z())));
        return s;
    }

    private void poser(CommandSender qui, String nom, World w, Set<Long> cles, Plan plan, Plan avant, Map<Case, Fait> faits,
                       Map<Case, String> voulus) {
        Plan pose = new Plan();
        pose.monde = plan.monde;
        pose.meubles = avant == null ? new ArrayList<>() : avant.meubles;
        if (!noter(nom, pose)) {   // le disque refuse : rien n'est encore touché
            liberer(w, cles);
            refus(qui, "Impossible d'écrire le fichier d'annulation : rien n'est changé.");
            return;
        }
        List<Place> aFaire = new ArrayList<>(plan.meubles);
        aFaire.sort(Comparator.comparingInt(p -> p.y));   // de bas en haut : un meuble peut en porter un autre
        // la pose d'avant du même nom s'en va d'abord : le jeu devient ce que montre Blender
        List<Place> restent = Plan.inchanges(pose.meubles, aFaire, p -> aNous(nom, w, p) != null);
        List<Place> partent = new ArrayList<>(pose.meubles);
        partent.removeAll(restent);
        int retires = retirer(joueur(qui), nom, w, partent);
        pose.meubles = new ArrayList<>(restent);
        noter(nom, pose);
        List<Texte> refuses = new ArrayList<>();
        int blocs = 0;
        if (!voulus.isEmpty() || !faits.isEmpty()) {
            Set<Case> places = new HashSet<>(), vivants = new HashSet<>();
            occupants(w, voulus.keySet(), places, vivants);
            blocs = Murs.poser(w, faits, voulus, places, vivants, refuses, l -> noterBlocs(nom, w, l));
        }
        if (blocs < 0) {
            liberer(w, cles);
            refus(qui, "Impossible d'écrire l'annulation des blocs : pose arrêtée, {} anciens meubles retirés.", retires);
            return;
        }
        int mis = blocs;
        int[] i = {0};
        BukkitTask[] t = new BukkitTask[1];
        t[0] = Bukkit.getScheduler().runTaskTimer(this, () -> {
            for (int n = 0; n < PAR_TIC && i[0] < aFaire.size(); n++) {
                Place p = aFaire.get(i[0]++);
                Texte non;
                try {
                    non = poserUn(joueur(qui), nom, w, p);
                } catch (RuntimeException ex) {
                    getLogger().log(java.util.logging.Level.WARNING, Texte.de("Pose « {} » : {}", nom, p.texte()).toString(), ex);
                    non = Texte.raison(ex);
                }
                if (non == null) {
                    pose.meubles.add(p);
                } else {
                    refuses.add(Texte.de("{} : {}", p.texte(), non));
                }
            }
            boolean ecrit = noter(nom, pose);   // à chaque passage : une coupure ne perd pas l'annulation
            if (i[0] < aFaire.size() && ecrit) {
                return;
            }
            t[0].cancel();
            liberer(w, cles);
            if (pose.meubles.isEmpty() && !Files.exists(fichier("blocs", nom))) {   // rien en jeu : rien à annuler
                try {
                    Files.deleteIfExists(fichier("poses", nom));
                } catch (IOException ex) {
                    getLogger().warning(Texte.de("Pose « {} » : {}", nom, ex).toString());
                }
            }
            ok(qui, "{}{} meubles posés{}{}. <gray>Tout retirer : /directworld annuler {}", mis == 0 ? "" : Texte.de("{} blocs, ", mis),
                    pose.meubles.size() - restent.size(), retires == 0 ? "" : Texte.de(" ({} anciens retirés)", retires),
                    restent.isEmpty() ? "" : Texte.de(", {} déjà en place", restent.size()), nom);
            if (!ecrit) {
                refus(qui, "Pose arrêtée : le fichier d'annulation ne s'écrit plus (détail dans la console).");
            }
            if (!refuses.isEmpty()) {
                refus(qui, "{} à revoir :", refuses.size());
                refuses.stream().limit(8).forEach(r -> r.dire(qui, "<gray>· "));
                if (refuses.size() > 8) {
                    dire(qui, "<gray>· ", "et {} autres", refuses.size() - 8);
                }
            }
        }, 1L, 1L);
    }

    /** Pose un meuble ; null, ou pourquoi il est sauté. */
    private Texte poserUn(Player qui, String nom, World w, Place p) {
        Meubles.Fiche f = meubles.fiche(p.id);
        Case c = new Case(p.x, p.y, p.z);
        if (c.horsMonde(w)) {
            return Texte.de("hors du monde");
        }
        BlockFace face = p.face();
        Meubles.Surfaces s = f.surfaces();
        if (!(face == BlockFace.UP ? s.sol() : face == BlockFace.DOWN ? s.plafond() : s.mur())) {
            return Texte.de(face == BlockFace.UP ? "il ne se pose pas au sol" : face == BlockFace.DOWN ? "il ne se pose pas au plafond" : "il ne se pose pas au mur");
        }
        Block racine = c.bloc(w);
        if (!racine.isEmpty() && !racine.isReplaceable() || meubleSur(racine) || occupee(racine)) {
            return Texte.de("la place est prise");
        }
        for (int[] d : meubles.tournees(f, p.yaw, face)) {
            Block b = racine.getRelative(d[0], d[1], d[2]);
            if (Case.de(b).horsMonde(w)) {
                return Texte.de("hors du monde");
            }
            if (!b.isEmpty() || occupee(b)) {
                return Texte.de("la place est prise");   // herbe ou eau comprise : une barrière l'effacerait sans retour
            }
            for (Entity e : w.getNearbyEntities(BoundingBox.of(b), DirectWorld::vivant)) {
                return Texte.de(e instanceof Player ? "{} est à cette place" : "{} est à cette place (éloigne les animaux et les monstres, éclaire la pièce)", e.getName());
            }
        }
        Block appui = racine.getRelative(face.getOppositeFace());
        if (!p.decale() && !appui.getType().isSolid() && !occupee(appui)) {
            return Texte.de(face == BlockFace.UP ? "pas de sol dessous" : face == BlockFace.DOWN ? "pas de plafond au-dessus" : "pas de mur derrière");
        }
        Entity e = meubles.poser(p.id, racine.getLocation(), p.yaw, face, p.decale() ? new Vector3f(p.dx, p.dy, p.dz) : new Vector3f());
        if (e == null) {
            return Texte.de("refusé par {}", meubles.plugin());
        }
        e.getPersistentDataContainer().set(marque, PersistentDataType.STRING, nom);
        p.uuid = e.getUniqueId().toString();
        if (!meubles.annoncer(e, qui)) {
            meubles.retirer(e, null);
            return Texte.de("refusé par un autre plugin");
        }
        return null;
    }

    /** Le joueur qui a tapé la commande, ou null : console, ou joueur parti pendant la pose. */
    private static Player joueur(CommandSender qui) {
        return qui instanceof Player j && j.isOnline() ? j : null;
    }

    /** Un porte-armure ne gêne pas : ce sont souvent les sièges cachés des meubles. */
    private static boolean vivant(Entity e) {
        return e instanceof LivingEntity && !(e instanceof ArmorStand);
    }

    private boolean meubleSur(Block b) {
        return meubles != null && !b.getWorld().getNearbyEntities(BoundingBox.of(b).expand(0, 3, 0),
                x -> meubles.id(x) != null && meubles.racine(x).equals(b)).isEmpty();
    }

    /** Bloquée par un meuble qui n'y met pas de barrière (CraftEngine). */
    private boolean occupee(Block b) {
        return meubles != null && b.getWorld().getNearbyEntities(BoundingBox.of(b).expand(PORTEE)).stream()
                .anyMatch(x -> meubles.id(x) != null && meubles.occupees(x).contains(b));
    }

    /** Parmi ces cases : celles d'un meuble sans barrière (tapis…), et celles où quelqu'un se tient. */
    private void occupants(World w, Collection<Case> cases, Set<Case> places, Set<Case> vivants) {
        BoundingBox tout = null;
        for (Case c : cases) {
            BoundingBox b = new BoundingBox(c.x(), c.y(), c.z(), c.x() + 1, c.y() + 1, c.z() + 1);
            tout = tout == null ? b : tout.union(b);
        }
        for (Entity e : tout == null ? List.<Entity>of() : w.getNearbyEntities(tout.expand(PORTEE))) {
            if (meubles != null && meubles.id(e) != null) {
                places.add(Case.de(meubles.racine(e)));
                meubles.occupees(e).forEach(b -> places.add(Case.de(b)));
            } else if (vivant(e)) {
                BoundingBox b = e.getBoundingBox();
                for (int x = (int) Math.floor(b.getMinX()); x < b.getMaxX(); x++) {
                    for (int y = (int) Math.floor(b.getMinY()); y < b.getMaxY(); y++) {
                        for (int z = (int) Math.floor(b.getMinZ()); z < b.getMaxZ(); z++) {
                            vivants.add(new Case(x, y, z));
                        }
                    }
                }
            }
        }
    }

    // ───────────────────────────── annuler

    private void annuler(CommandSender qui, String demande) {
        List<String> poses = noms("poses");
        String nom = demande != null ? demande : poses.isEmpty() ? null : poses.get(0);
        if (nom == null || !poses.contains(nom)) {
            refus(qui, nom == null ? "Rien à annuler." : "Rien à annuler pour « {} ».", nom);
            return;
        }
        Plan pose;
        World w;
        Map<Case, Fait> faits;
        try {
            pose = pose(nom);
            w = Bukkit.getWorld(pose.monde);
            if (w == null) {
                throw new Texte.Refus("le monde « {} » n'est pas chargé", pose.monde);
            }
            if (meubles == null && !pose.meubles.isEmpty()) {
                throw new Texte.Refus("le plugin de meubles n'est pas là");
            }
            faits = faits(nom, w);
        } catch (IOException ex) {
            refus(qui, "Annulation impossible : {}.", Texte.raison(ex));
            return;
        }
        Set<Long> cles = troncons(pose, faits);
        avecTroncons(qui, w, cles, () -> {
            int n = retirer(joueur(qui), nom, w, pose.meubles), blocs = Murs.annuler(w, faits);
            List<Place> gardes = pose.meubles.stream().filter(p -> aNous(nom, w, p) != null).toList();
            noterBlocs(nom, w, faits);
            liberer(w, cles);
            if (gardes.isEmpty() && faits.isEmpty()) {
                try {
                    Files.deleteIfExists(fichier("poses", nom));
                } catch (IOException ex) {
                    getLogger().warning(Texte.de("Annuler « {} » : {}", nom, ex).toString());
                }
            } else {
                pose.meubles = gardes;
                noter(nom, pose);
            }
            ok(qui, "« {} » annulé : {} meubles retirés{}. <gray>Les remettre : /directworld poser {}", nom, n,
                    blocs == 0 ? "" : Texte.de(", {} blocs remis comme avant", blocs), nom);
            if (!gardes.isEmpty() || !faits.isEmpty()) {
                refus(qui, "{} meubles et {} blocs n'ont pas pu être retirés : relance l'annulation.", gardes.size(), faits.size());
            }
        });
    }

    /** Retire ces meubles, de haut en bas ; un meuble enlevé ou refait à la main n'est plus à nous. */
    private int retirer(Player qui, String nom, World w, List<Place> l) {
        List<Place> ordre = new ArrayList<>(l);
        ordre.sort(Comparator.comparingInt((Place p) -> p.y).reversed());
        int n = 0;
        for (Place p : ordre) {
            Entity e = aNous(nom, w, p);
            if (e != null && meubles.retirer(e, qui)) {
                n++;
            }
        }
        return n;
    }

    /** L'entité de ce meuble si elle est encore là et vient bien de ce plan, sinon null. */
    private Entity aNous(String nom, World w, Place p) {
        Entity e;
        try {
            e = p.uuid == null || meubles == null ? null : Bukkit.getEntity(UUID.fromString(p.uuid));
        } catch (IllegalArgumentException ex) {
            e = null;
        }
        return e != null && e.isValid() && e.getWorld() == w && p.id.equals(meubles.id(e))
                && nom.equals(e.getPersistentDataContainer().get(marque, PersistentDataType.STRING)) ? e : null;
    }

    // ───────────────────────────── meubles créés dans Blender

    /** Date et taille d'un fichier : change dès qu'il est renvoyé. */
    private String marque(String quoi, String nom) {
        java.io.File f = fichier(quoi, nom).toFile();
        return f.lastModified() + " " + f.length();
    }

    /** Toutes les trois secondes, si quelqu'un peut s'en servir : annonce les meubles qui viennent d'arriver. N'ajoute jamais rien. */
    private void guetter() {
        List<? extends Player> gens = Bukkit.getOnlinePlayers().stream().filter(j -> j.hasPermission("directworld.admin")).toList();
        if (gens.isEmpty()) {
            return;
        }
        for (String id : noms("nouveaux")) {
            String m = marque("nouveaux", id);
            if (m.equals(annonces.get(id))) {
                continue;
            }
            int fois = attente.merge(id + " " + m, 1, Integer::sum);
            if (fois < 2) {
                continue;   // peut-être encore en train d'arriver
            }
            Nouveau n = null;
            Exception non = null;
            try {
                n = Nouveau.lire(Files.readString(fichier("nouveaux", id)), id);
            } catch (IOException | RuntimeException ex) {
                non = ex;
            }
            if (non != null && fois < 5) {
                continue;
            }
            annonces.put(id, m);
            attente.keySet().removeIf(c -> c.startsWith(id + " "));
            for (Player j : gens) {
                if (non != null) {
                    refus(j, "« {} » refusé : {}.", id, Texte.raison(non));
                } else {
                    annoncer(j, id, n);
                }
            }
        }
    }

    private static void annoncer(Player j, String id, Nouveau n) {
        boolean fr = Texte.francais(j);
        String c = "/directworld " + (fr ? "recevoir " : "get ") + id;
        j.sendRichMessage("<gold>[DirectWorld] <white>" + Texte.de("« {} » arrive de Blender.", propre(n.nom())).en(fr)
                + " <green><click:run_command:'" + c + "'><hover:show_text:\"" + Texte.de("L'ajoute et te le donne. Tous les joueurs rechargent le pack.").en(fr)
                + "\">[" + Texte.de("Le recevoir").en(fr) + "]</hover></click> <gray><click:run_command:'" + c + " -'>[" + Texte.de("Plus tard").en(fr) + "]</click>");
        if (n.clic().equals("commande")) {
            dire(j, "<yellow>", "Au clic, il lance : /{}", propre(n.commande()));
        }
    }

    /** Un texte venu d'un fichier, montré tel quel : aucune balise. */
    private static String propre(String s) {
        return s.replaceAll("[<\\\\]", "");
    }

    private void recevoir(CommandSender qui, String id, boolean tard) {
        if (tard) {
            dire(qui, "<gray>", "Il t'attend. Quand tu veux : /directworld recevoir {}", id);
            return;
        }
        boolean deja = meubles != null && meubles.ajoute(id) && marque("nouveaux", id).equals(ajoutes.get(id));
        if (!deja && !ajouter(qui, id, true) || !(qui instanceof Player j)) {
            return;
        }
        ItemStack it = meubles.objet(id);
        if (it == null) {
            refus(qui, "Il est ajouté, mais pas encore prêt. Dans un instant : /directworld donner {}", id);
        } else if (j.getInventory().getItemInMainHand().isEmpty()) {
            j.getInventory().setItemInMainHand(it);
            getLogger().info(Texte.de("Meuble « {} » x{} donné à {} par {}.", id, 1, j.getName(), j.getName()).toString());
            ok(qui, "« {} » est dans ta main. <gray>Pose-le d'un clic droit.", id);
        } else {
            donner(qui, new String[]{"donner", id});
        }
    }

    /** court : un clic sur « Le recevoir », la suite est faite pour la personne. Vrai si le meuble est au catalogue. */
    private boolean ajouter(CommandSender qui, String id, boolean court) {
        Path f = fichier("nouveaux", id);
        if (meubles == null || !Files.isRegularFile(f)) {
            refus(qui, meubles == null ? "Aucun plugin de meubles sur ce serveur." : "Aucun meuble « {} » : envoie-le depuis Blender.", id);
            return false;
        }
        boolean refait = meubles.ajoute(id);
        try {
            String m = marque("nouveaux", id);
            Nouveau n = Nouveau.lire(Files.readString(f), id);
            meubles.ajouter(n);
            getLogger().info(Texte.de(refait ? "Meuble « {} » refait par {}{}." : "Meuble « {} » ajouté par {}{}.", id, qui.getName(),
                    n.clic().equals("commande") ? Texte.de(", au clic : {}", n.commande()) : "").toString());
            ajoutes.put(id, m);
            annonces.put(id, m);
            prevenir(qui, n);
            ok(qui, court ? "« {} » {}. <gray>Le pack se refait." : "« {} » {}. <gray>Le pack se refait, et il arrive dans le catalogue de Blender. Pour l'avoir en main : /directworld donner {}.",
                    id, refait ? Texte.de("refait") : Texte.de("ajouté à {}", meubles.plugin()), id);
            return true;
        } catch (IOException | RuntimeException ex) {
            if (ex instanceof RuntimeException) {
                getLogger().log(java.util.logging.Level.WARNING, Texte.de("Meuble « {} »", id).toString(), ex);
            }
            refus(qui, "« {} » refusé : {}.", id, Texte.raison(ex));
            return false;
        }
    }

    /** Les meubles ajoutés avant la 0.10 : Blender n'en a pas été prévenu. Le plugin de meubles peut finir de démarrer après nous. */
    private void rattraper(int essais) {
        boolean manque = false;
        for (String id : noms("nouveaux")) {
            try {
                if (Files.exists(arrivee(id)) || !meubles.ajoute(id) || fichier("nouveaux", id).toFile().lastModified() > meubles.ajouteLe(id) + 600_000) {   // dix minutes : l'heure du PC et celle du serveur diffèrent
                    continue;   // déjà fait, ou renvoyé depuis sans « Le recevoir » : on attend ce clic
                }
                if (meubles.fiche(id) == null) {
                    manque = true;
                } else {
                    prevenir(null, Nouveau.lire(Files.readString(fichier("nouveaux", id)), id));
                }
            } catch (IOException | RuntimeException ex) {
                getLogger().warning(Texte.de("Meuble « {} » : Blender n'est pas prévenu : {}", id, ex).toString());
            }
        }
        if (manque && essais > 1) {
            getServer().getScheduler().runTaskLater(this, () -> rattraper(essais - 1), 200);
        }
    }

    /** Dépose pour Blender la fiche et l'aspect du meuble : il entre dans la zone ouverte sans la reprendre. */
    private void prevenir(CommandSender qui, Nouveau n) {
        try {
            Meubles.Fiche f = meubles.fiche(n.id(), Texte.francais(qui));
            Files.createDirectories(arrivee(n.id()).getParent());
            Path t = arrivee(n.id()).resolveSibling(n.id() + ".tmp");
            Files.write(t, n.arrivee(f, System.currentTimeMillis()));
            Files.move(t, arrivee(n.id()), StandardCopyOption.REPLACE_EXISTING);
        } catch (IOException | RuntimeException ex) {   // il est au catalogue quand même : un nouvel export le montrera
            getLogger().warning(Texte.de("Meuble « {} » : Blender n'est pas prévenu : {}", n.id(), ex).toString());
        }
    }

    private Path arrivee(String id) {
        return getDataFolder().toPath().resolve("catalogue").resolve(id + ".zip");
    }

    private void retirer(CommandSender qui, String id) {
        if (meubles == null || !meubles.ajoute(id)) {
            refus(qui, "« {} » n'a pas été ajouté par DirectWorld : je n'y touche pas.", id);
            return;
        }
        List<String> ou = new ArrayList<>();
        for (String nom : noms("poses")) {
            try {
                Plan p = pose(nom);
                if (p.meubles.stream().anyMatch(m -> id.equals(m.id))) {
                    ou.add(nom);
                }
            } catch (IOException ex) {
                getLogger().warning(Texte.de("Pose « {} » : {}", nom, ex).toString());
                ou.add(nom);   // dans le doute, on garde le meuble
            }
        }
        if (!ou.isEmpty()) {
            refus(qui, "« {} » est encore posé : /directworld annuler {}.", id, String.join(", ", ou));
            return;
        }
        for (World w : Bukkit.getWorlds()) {
            for (Entity e : w.getEntities()) {
                if (id.equals(meubles.id(e))) {
                    Block b = meubles.racine(e);
                    refus(qui, "« {} » est encore posé en {} {} {} ({}) : casse-le d'abord.", id, b.getX(), b.getY(), b.getZ(), w.getName());
                    return;
                }
            }
        }
        try {
            meubles.oublier(id);
            Files.deleteIfExists(arrivee(id));
            ok(qui, "« {} » retiré de {}. <gray>Un exemplaire posé à la main dans une partie de la carte non chargée y reste. Le remettre : /directworld ajouter {}",
                    id, meubles.plugin(), id);
        } catch (IOException ex) {
            getLogger().warning(Texte.de("Retirer « {} » : {}", id, ex).toString());
            refus(qui, "Impossible d'effacer ses fichiers (détail dans la console).");
        }
    }
}
