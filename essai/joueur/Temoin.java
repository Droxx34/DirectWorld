import io.th0rgal.oraxen.api.events.furniture.*;import org.bukkit.event.*;import java.util.*;
public class Temoin extends org.bukkit.plugin.java.JavaPlugin implements Listener{Set<UUID> pc=new HashSet<>();
public void onEnable(){getServer().getPluginManager().registerEvents(this,this);}
@EventHandler public void p(OraxenFurniturePlaceEvent e){if(e.getMechanic().getItemID().equals("chair")){e.setCancelled(true);getLogger().info("REFUSE chaise");return;}pc.add(e.getBaseEntity().getUniqueId());getLogger().info("POSE "+e.getMechanic().getItemID()+" par "+e.getPlayer().getName());}
@EventHandler public void b(OraxenFurnitureBreakEvent e){pc.remove(e.getBaseEntity().getUniqueId());getLogger().info("CASSE "+e.getMechanic().getItemID());}
@EventHandler public void i(OraxenFurnitureInteractEvent e){getLogger().info("CLIC "+e.getMechanic().getItemID()+" connu="+pc.contains(e.getBaseEntity().getUniqueId()));}}
