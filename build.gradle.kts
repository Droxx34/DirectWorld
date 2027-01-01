plugins { java }

group = "fr.directworld"

val jdk = property("java").toString().toInt()
java { toolchain { languageVersion = JavaLanguageVersion.of(jdk) } }

// chaque dépôt ne sert que ses propres groupes : rien n'est cherché au mauvais endroit
repositories {
    maven("https://repo.papermc.io/repository/maven-public/")
    exclusiveContent {
        forRepository { maven("https://maven.enginehub.org/repo/") }
        filter { includeGroupByRegex("com\\.sk89q.*|org\\.enginehub.*") }
    }
    exclusiveContent {
        forRepository { maven("https://repo.oraxen.com/releases") }
        filter { includeGroup("io.th0rgal") }
    }
    exclusiveContent {
        forRepository { maven("https://api.modrinth.com/maven") }
        filter { includeGroup("maven.modrinth") }
    }
    mavenCentral()
}

dependencies {
    compileOnly("io.papermc.paper:paper-api:${property("paper")}")
    compileOnly("com.sk89q.worldedit:worldedit-bukkit:${property("worldedit")}") { isTransitive = false }
    compileOnly("com.sk89q.worldedit:worldedit-core:${property("worldedit")}") { isTransitive = false }
    compileOnly("io.th0rgal:oraxen:${property("oraxen")}") { isTransitive = false }
    compileOnly("maven.modrinth:craftengine:${property("craftengine")}") { isTransitive = false }
    testImplementation("io.papermc.paper:paper-api:${property("paper")}")
    testImplementation(platform("org.junit:junit-bom:5.13.4"))
    testImplementation("org.junit.jupiter:junit-jupiter")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")
}

tasks.withType<JavaCompile>().configureEach {
    options.encoding = "UTF-8"
    options.release.set(jdk)
}
tasks.test { useJUnitPlatform() }
tasks.processResources {
    val v = mapOf("version" to project.version.toString())
    inputs.properties(v)
    filteringCharset = "UTF-8"
    filesMatching("plugin.yml") { expand(v) }
}
