package fr.directworld;

import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Fichier d'annulation des blocs (blocs/) : x, y, z, numéro du bloc d'avant, numéro du bloc mis. */
final class Registre {

    /** Une case changée : le bloc d'avant, et celui qu'on a mis. */
    record Fait(String avant, String mis) {
    }

    String monde;
    List<String> palette;
    int[] cases;

    static Registre de(String monde, Map<Case, Fait> faits) {
        Registre r = new Registre();
        Map<String, Integer> pal = new LinkedHashMap<>();
        r.monde = monde;
        r.cases = new int[faits.size() * 5];
        int i = 0;
        for (var e : faits.entrySet()) {
            r.cases[i++] = e.getKey().x();
            r.cases[i++] = e.getKey().y();
            r.cases[i++] = e.getKey().z();
            r.cases[i++] = numero(pal, e.getValue().avant());
            r.cases[i++] = numero(pal, e.getValue().mis());
        }
        r.palette = new ArrayList<>(pal.keySet());
        return r;
    }

    private static int numero(Map<String, Integer> pal, String s) {
        Integer n = pal.putIfAbsent(s, pal.size());
        return n == null ? pal.size() - 1 : n;
    }

    Map<Case, Fait> faits() throws IOException {
        if (monde == null || palette == null || cases == null || cases.length % 5 != 0) {
            throw new Texte.Refus("fichier d'annulation des blocs illisible");
        }
        Map<Case, Fait> l = new LinkedHashMap<>();
        for (int i = 0; i < cases.length; i += 5) {
            if (Math.min(cases[i + 3], cases[i + 4]) < 0 || Math.max(cases[i + 3], cases[i + 4]) >= palette.size()) {
                throw new Texte.Refus("fichier d'annulation des blocs illisible");
            }
            l.put(new Case(cases[i], cases[i + 1], cases[i + 2]), new Fait(palette.get(cases[i + 3]), palette.get(cases[i + 4])));
        }
        return l;
    }
}
