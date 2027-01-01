package fr.directworld.meubles;

import fr.directworld.Texte;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.bukkit.Location;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.joml.Quaternionf;
import org.joml.Vector3f;

/**
 * Le seul lien avec le plugin de meubles du serveur : une classe par plugin (Oraxen, CraftEngine, Nexo…). Pour en ajouter
 * un, écrire cette interface et l'inscrire dans DirectWorld.trouver. Tout est appelé sur le fil principal.
 */
public interface Meubles {

    /** Où un meuble peut se poser. */
    record Surfaces(boolean sol, boolean mur, boolean plafond) {
    }

    /**
     * Ce qu'on voit, pour l'aperçu dans Blender.
     *
     * @param modele   définition d'objet du pack (« espace:chemin »)
     * @param contexte position d'affichage du modèle : fixed, head, none…
     * @param matrice  16 nombres, colonne par colonne : de l'objet (déjà mis en position d'affichage) au monde, comptés
     *                 depuis le centre de la case (Fiche) ou depuis l'entité (vue)
     * @param plus     les autres objets affichés par le même meuble, chacun avec sa matrice, ou null
     */
    record Vue(String modele, String contexte, float[] matrice, List<Vue> plus) {
    }

    /**
     * @param dossier  fichier ou groupe d'où vient le meuble : aide à deviner sa catégorie
     * @param modele   modèle affiché (« espace:chemin »), ou null
     * @param barrieres cases bloquées, meuble tourné à 0 ; vide si on passe à travers
     * @param libre     peut être décalé au pixel et tourné à n'importe quel angle ; sinon au pas de 45°
     * @param vues      l'aperçu tourné à 0 (face au sud) : « sol », « mur », « plafond », et « mur_bas » s'il change contre
     *                  un mur quand il y a un sol dessous
     * @param cases     cases bloquées selon la pose (« sol », « mur », « plafond ») si elles changent, sinon null : « barrieres »
     */
    record Fiche(String id, String nom, String dossier, String modele, String materiau, Surfaces surfaces, List<int[]> barrieres,
                 boolean libre, Map<String, Vue> vues, Map<String, List<int[]>> cases) {

        List<int[]> bloquees(BlockFace face) {
            return cases == null ? barrieres : cases.getOrDefault(face == BlockFace.UP ? "sol" : face == BlockFace.DOWN ? "plafond" : "mur", barrieres);
        }
    }

    String plugin();

    /** Le pack de textures fabriqué par ce plugin, depuis le dossier « plugins », ou null. */
    String pack();

    /** La phrase à dire quand ce pack n'existe pas encore : la commande qui le fabrique. */
    default Texte refaire() {
        return Texte.de("redémarre, ou recharge {}.", plugin());
    }

    /** Les réglages d'envoi du pack qui surprennent souvent, en une phrase chacun. Jamais une adresse ni un mot de passe. */
    default List<Texte> soucisDuPack() {
        return List.of();
    }

    Collection<Fiche> catalogue();

    /** Le même, avec les noms dans la langue de la personne si ce plugin en a plusieurs. */
    default Collection<Fiche> catalogue(boolean francais) {
        return catalogue();
    }

    /** Fiche d'un meuble, ou null s'il n'existe pas. */
    Fiche fiche(String id);

    /** La même avec son aperçu, comme dans le catalogue. */
    default Fiche fiche(String id, boolean francais) {
        return catalogue(francais).stream().filter(f -> f.id().equals(id)).findFirst().orElse(null);
    }

    /** Les identifiants des meubles, pour compléter une commande. */
    default List<String> ids() {
        return catalogue().stream().map(Fiche::id).toList();
    }

    /** Un exemplaire à poser à la main, ou null si ce meuble n'existe pas. */
    ItemStack objet(String id);

    /** L'identifiant du meuble dont c'est l'entité principale, sinon null (zones de clic, sièges…). */
    String id(Entity e);

    /** La case où ce meuble a été posé : son entité peut être décalée, un peu plus bas ou plus haut. */
    default Block racine(Entity e) {
        return e.getLocation().getBlock();
    }

    /**
     * Les cases que ce meuble bloque sans y mettre de bloc : un plugin qui pose des barrières n'a rien à dire, on les voit
     * déjà dans le monde.
     */
    default List<Block> occupees(Entity e) {
        return List.of();
    }

    /** L'aperçu d'un meuble déjà posé, ou null. */
    Vue vue(Entity e);

    /**
     * Pose un meuble dans cette case.
     *
     * @param face     UP au sol, DOWN au plafond, sinon le côté du mur
     * @param decalage en blocs du monde, depuis sa place normale
     * @return son entité principale, ou null si le plugin refuse
     */
    Entity poser(String id, Location c, float yaw, BlockFace face, Vector3f decalage);

    /**
     * Prévient les autres plugins qu'un meuble vient d'être posé, comme si ce joueur l'avait posé à la main : un plugin qui
     * enregistre ses ordinateurs, ses caisses… à la pose les reconnaît. Faux si l'un d'eux refuse le meuble. Sans joueur
     * (console), rien n'est envoyé.
     */
    boolean annoncer(Entity e, Player qui);

    /**
     * Retire le meuble avec ses barrières. Un contenu (coffre…) tombe au sol : il ne se perd jamais.
     *
     * @param qui le joueur à annoncer aux autres plugins, ou null (console) ; si l'un d'eux refuse, le meuble reste
     */
    boolean retirer(Entity e, Player qui);

    /** Les cases bloquées par ce meuble une fois tourné, comptées depuis sa case. */
    default List<int[]> tournees(Fiche f, float yaw, BlockFace face) {
        return f.bloquees(face).stream().map(o -> tourner(o, yaw)).toList();
    }

    /** Même calcul que BlockLocation.groundRotate d'Oraxen : la profondeur est comptée à l'envers du monde. */
    static int[] tourner(int[] o, float yaw) {
        float angle = 360 - yaw;
        double a = Math.toRadians(angle);
        int x = (int) Math.round(Math.cos(a) * o[0] - Math.sin(a) * o[2]);
        int z = (int) Math.round(Math.sin(a) * o[0] - Math.cos(a) * o[2]);
        return new int[]{x, o[1], angle % 180 > 1 ? -z : z};
    }

    /** Un décalage du monde dans le repère d'une entité affichée, tournée par son lacet et son tangage. */
    static Vector3f local(float yaw, float pitch, Vector3f d) {
        return new Quaternionf().rotationYXZ((float) Math.toRadians(-yaw), (float) Math.toRadians(pitch), 0).conjugate().transform(new Vector3f(d));
    }

    /** Vrai si ce meuble du catalogue a été ajouté par DirectWorld. */
    boolean ajoute(String id);

    /** Quand DirectWorld l'a ajouté, ou refait, pour la dernière fois (date de son fichier de réglages). */
    long ajouteLe(String id);

    /** Ajoute un meuble créé dans Blender, ou le remplace, puis fait relire le catalogue et refaire le pack. */
    void ajouter(Nouveau n) throws IOException;

    /** Enlève du catalogue un meuble ajouté par DirectWorld ; ceux des autres ne sont jamais touchés. */
    void oublier(String id) throws IOException;

    // ───────────────────────────── pour les adaptateurs : les fichiers d'un meuble créé dans Blender

    static List<Path> fichiers(Path reglages, Path assets, String id) {
        List<Path> l = new ArrayList<>(List.of(reglages));
        Nouveau.chemins(id).forEach(c -> l.add(assets.resolve(c)));
        return l;
    }

    /** Leur contenu d'avant (null : absent), pour tout remettre si le plugin refuse. */
    static Map<Path, byte[]> garder(List<Path> l) throws IOException {
        Map<Path, byte[]> avant = new LinkedHashMap<>();
        for (Path p : l) {
            avant.put(p, Files.isRegularFile(p) ? Files.readAllBytes(p) : null);
        }
        return avant;
    }

    static void remettre(Map<Path, byte[]> avant) throws IOException {
        for (Map.Entry<Path, byte[]> e : avant.entrySet()) {
            if (e.getValue() == null) {
                Files.deleteIfExists(e.getKey());
            } else {
                Files.write(e.getKey(), e.getValue());
            }
        }
    }

    /** Écrit son modèle et ses images ; ceux d'une version d'avant qui ne servent plus s'en vont. */
    static void ecrire(Nouveau n, Path assets) throws IOException {
        for (String c : Nouveau.chemins(n.id())) {
            Files.deleteIfExists(assets.resolve(c));
        }
        for (Map.Entry<String, byte[]> e : n.pack().entrySet()) {
            Path p = assets.resolve(e.getKey());
            Files.createDirectories(p.getParent());
            Files.write(p, e.getValue());
        }
    }
}
