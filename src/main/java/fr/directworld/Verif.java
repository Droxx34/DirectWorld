package fr.directworld;

import fr.directworld.meubles.Meubles;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import org.bukkit.Bukkit;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.plugin.Plugin;
import org.bukkit.plugin.PluginManager;

/** « /directworld verifier » : regarde ce qui empêche souvent que ça marche, et dit quoi faire. Ne change rien. */
final class Verif {

    private final List<Texte> lignes = new ArrayList<>();
    private int rouges, oranges;

    static void montrer(CommandSender qui, Path dossier, String version, Meubles meubles, List<String> enAttente) {
        Verif v = new Verif();
        v.serveur(dossier, version);
        v.meubles(meubles, dossier.getParent(), enAttente);
        v.joueurs(meubles);
        Texte.de("Vérification de DirectWorld").dire(qui, "<gold>");
        v.lignes.forEach(t -> t.dire(qui, ""));
        if (v.rouges > 0) {
            Texte.de("{} à réparer.", v.rouges).dire(qui, "<red>");
        } else if (v.oranges > 0) {
            Texte.de("Ça peut marcher, mais lis les lignes en jaune.").dire(qui, "<yellow>");
        } else {
            Texte.de("Tout est bon de ce côté. <gray>Côté Blender : ouvre une zone exportée.").dire(qui, "<green>");
        }
    }

    private void bien(String modele, Object... valeurs) {
        lignes.add(Texte.de("<green>✔ <white>{}", Texte.de(modele, valeurs)));
    }

    private void note(String modele, Object... valeurs) {
        lignes.add(Texte.de("<gray>• {}", Texte.de(modele, valeurs)));
    }

    private void attention(String modele, Object... valeurs) {
        oranges++;
        lignes.add(Texte.de("<yellow>! {}", Texte.de(modele, valeurs)));
    }

    private void non(String modele, Object... valeurs) {
        rouges++;
        lignes.add(Texte.de("<red>✖ {}", Texte.de(modele, valeurs)));
    }

    private static Plugin actif(String nom) {
        PluginManager m = Bukkit.getPluginManager();
        return m.isPluginEnabled(nom) ? m.getPlugin(nom) : null;
    }

    private static String version(Plugin p) {
        return p.getName() + " " + p.getPluginMeta().getVersion().replace("<", "");
    }

    private void serveur(Path dossier, String version) {
        bien("Minecraft {}, DirectWorld {}", Bukkit.getMinecraftVersion(), version);
        Plugin we = actif("WorldEdit");
        if (we == null) {
            non("WorldEdit n'est pas actif : regarde son erreur au démarrage, dans la console.");
        } else {
            bien("{}", version(we));
        }
        try {
            Files.createDirectories(dossier);
            Files.delete(Files.createTempFile(dossier, "essai", ".tmp"));
        } catch (IOException ex) {
            non("Impossible d'écrire dans plugins/DirectWorld : disque plein, ou droits du dossier.");
        }
    }

    private void meubles(Meubles m, Path plugins, List<String> enAttente) {
        List<String> autres = List.of("Oraxen", "CraftEngine", "Nexo", "ItemsAdder").stream()
                .filter(n -> Bukkit.getPluginManager().getPlugin(n) != null && (m == null || !n.equals(m.plugin()))).toList();
        if (m == null) {
            if (autres.isEmpty()) {
                non("Aucun plugin de meubles. CraftEngine est gratuit : modrinth.com/plugin/craftengine");
            } else {
                non("{} : en erreur au démarrage, ou pas encore pris en charge. Seuls les murs se posent.", String.join(", ", autres));
            }
            return;
        }
        if (!autres.isEmpty()) {
            note("Aussi présents, pas utilisés : {}.", String.join(", ", autres));
        }
        int n = m.ids().size();
        Plugin p = actif(m.plugin());
        String nom = p == null ? m.plugin() : version(p);
        if (n == 0) {
            attention("{} : aucun meuble pour l'instant.", nom);
        } else {
            bien("{} : {} meubles", nom, n);
        }
        if (!enAttente.isEmpty()) {
            attention("Reçus de Blender, pas encore ajoutés : {}. À faire : /directworld ajouter <gray>{}",
                    String.join(", ", enAttente.subList(0, Math.min(5, enAttente.size()))) + (enAttente.size() > 5 ? "…" : ""), enAttente.getFirst());
        }
        if (m.pack() != null && !Files.isRegularFile(plugins.resolve(m.pack()))) {
            non("Le pack de textures n'est pas encore fait : {}", m.refaire());
        }
        m.soucisDuPack().forEach(t -> note("{}", t));
    }

    /** Un meuble invisible vient presque toujours de là : le pack n'est pas arrivé chez le joueur, ou son jeu est trop vieux. */
    private void joueurs(Meubles m) {
        if (actif("ViaBackwards") != null) {
            note("ViaBackwards : un joueur avec un Minecraft plus ancien que le serveur peut ne pas voir certains meubles.");
        }
        if (actif("Geyser-Spigot") != null || actif("floodgate") != null) {
            note("Joueurs Bedrock : ils ne voient pas ces meubles sans un pack Bedrock à part.");
        }
        if (m == null) {
            return;
        }
        if (Bukkit.getOnlinePlayers().isEmpty()) {
            attention("Personne en ligne : connecte-toi, puis refais cette commande pour savoir si le pack arrive.");
            return;
        }
        List<String> recu = new ArrayList<>(), refuse = new ArrayList<>(), rate = new ArrayList<>(), encours = new ArrayList<>(), rien = new ArrayList<>();
        for (Player j : Bukkit.getOnlinePlayers()) {
            (j.getResourcePackStatus() == null ? rien : switch (j.getResourcePackStatus()) {
                case SUCCESSFULLY_LOADED -> recu;
                case DECLINED, DISCARDED -> refuse;
                case ACCEPTED, DOWNLOADED -> encours;
                default -> rate;
            }).add(j.getName());
        }
        if (!recu.isEmpty()) {
            bien("Pack bien reçu : {}", noms(recu));
        }
        if (!encours.isEmpty()) {
            attention("Pack en cours de téléchargement : {}. Refais la commande dans une minute.", noms(encours));
        }
        if (!refuse.isEmpty()) {
            attention("Pack refusé : {}. Dans la liste des serveurs : Modifier, « Packs de ressources : activés ».", noms(refuse));
        }
        if (!rate.isEmpty()) {
            non("Pack pas arrivé : {}. L'adresse d'envoi du pack est à régler dans {}.", noms(rate), m.plugin());
        }
        if (!rien.isEmpty()) {
            non("Aucun pack envoyé : {}. Reconnecte-toi ; sinon l'envoi est à régler dans {}.", noms(rien), m.plugin());
        }
    }

    private static String noms(List<String> l) {
        return String.join(", ", l.subList(0, Math.min(8, l.size()))) + (l.size() > 8 ? "… (" + l.size() + ")" : "");
    }
}
