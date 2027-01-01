package fr.directworld;

import static org.junit.jupiter.api.Assertions.*;

import fr.directworld.Registre.Fait;
import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

class PlanTest {

    private static String plan(String meuble) {
        return "{\"format\":1,\"monde\":\"world\",\"meubles\":[" + meuble + "]}";
    }

    @Test
    void litUnPlan() throws IOException {
        Plan p = Plan.lire("{\"format\":1,\"monde\":\"world\",\"meubles\":[{\"id\":\"chaise\",\"x\":1,\"y\":2,\"z\":3,\"yaw\":-90}],"
                + "\"blocs\":{\"palette\":[\"minecraft:stone\"],\"cases\":[4,5,6,0]}}");
        assertEquals("up", p.meubles.get(0).face);
        assertEquals(270f, p.meubles.get(0).yaw);
        assertEquals(Map.of(new Case(4, 5, 6), "minecraft:stone"), p.voulus());
    }

    @Test
    void refuseLesPlansFaux() {
        for (String s : List.of("rien", "{}", plan("null"), plan("{\"id\":\"a\",\"face\":\"nord\"}"), plan("{\"id\":\"a\",\"dx\":0.9}"),
                "{\"format\":2,\"monde\":\"world\",\"meubles\":[]}",
                "{\"format\":1,\"monde\":\"world\",\"meubles\":[],\"blocs\":{\"palette\":[],\"cases\":[1,2,3,0]}}")) {
            assertThrows(IOException.class, () -> Plan.lire(s), s);
        }
    }

    @Test
    void gardeCeQuiNaPasBouge() throws IOException {
        String chaise = "{\"id\":\"chaise\",\"x\":1,\"y\":2,\"z\":3}", table = "{\"id\":\"table\",\"x\":5,\"y\":2,\"z\":3}";
        List<Plan.Place> avant = Plan.lire(plan(chaise + "," + table)).meubles, neuf = new ArrayList<>(Plan.lire(plan(chaise)).meubles);
        assertEquals(List.of(avant.get(0)), Plan.inchanges(avant, neuf, p -> true));
        assertTrue(neuf.isEmpty());
    }

    @Test
    void registreAllerRetour() throws IOException {
        Map<Case, Fait> l = new LinkedHashMap<>();
        l.put(new Case(1, -60, 3), new Fait("minecraft:air", "minecraft:stone"));
        l.put(new Case(2, -60, 3), new Fait("minecraft:stone", "minecraft:air"));
        assertEquals(l, Registre.de("world", l).faits());
    }

    @Test
    void decalageDansLeRepereDuMeuble() {
        // tourné de 90 (ouest) : l'avant du meuble est vers -x
        var v = fr.directworld.meubles.Meubles.local(90, 0, new org.joml.Vector3f(-0.25f, 0.1f, 0));
        assertEquals(0, v.x, 1e-5);
        assertEquals(0.1f, v.y, 1e-5);
        assertEquals(0.25f, v.z, 1e-5);
    }
}
