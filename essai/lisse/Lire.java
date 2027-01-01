import java.nio.file.*; import com.google.gson.*; import com.mojang.serialization.JsonOps;
/** Relit des définitions d'objet (items/<id>.json) avec le code du jeu : ce qu'il refuse ne se verrait pas. */
public class Lire { public static void main(String[] a) throws Exception {
 net.minecraft.SharedConstants.tryDetectVersion();
 try { net.minecraft.server.Bootstrap.bootStrap(); } catch (Throwable t) { System.out.println("bootstrap: "+t); }
 net.minecraft.client.renderer.item.ItemModels.bootstrap(); net.minecraft.client.color.item.ItemTintSources.bootstrap();
 net.minecraft.client.renderer.item.properties.select.SelectItemModelProperties.bootstrap();
 for (String f : a) { var r = net.minecraft.client.renderer.item.ClientItem.CODEC.parse(JsonOps.INSTANCE, JsonParser.parseString(Files.readString(Path.of(f))));
  System.out.println(Path.of(f).getFileName()+" : "+r.error().map(e->"REFUSE "+e.message().substring(0,Math.min(400,e.message().length()))).orElse("accepte, "+r.result().map(c->c.model().getClass().getSimpleName()).orElse("")));
 } } }
