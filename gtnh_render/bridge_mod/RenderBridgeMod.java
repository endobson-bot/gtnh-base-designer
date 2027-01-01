package com.endobson.renderbridge;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import cpw.mods.fml.common.FMLCommonHandler;
import cpw.mods.fml.common.Mod;
import cpw.mods.fml.common.event.FMLInitializationEvent;
import cpw.mods.fml.common.eventhandler.SubscribeEvent;
import cpw.mods.fml.common.gameevent.TickEvent;
import cpw.mods.fml.common.registry.GameData;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStreamWriter;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

@Mod(modid = "renderbridge", name = "GTNH Render Bridge", version = "1.0.0", acceptableRemoteVersions = "*")
public class RenderBridgeMod {
    private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();

    private File bridgeDir;
    private boolean launchedWorld = false;
    private boolean wroteReady = false;
    private int mainMenuTicks = 0;

    // Active render job state (synchronized between ServerTick and Client/RenderTick)
    private volatile RenderRequest activeReq = null;
    private volatile boolean pasteDone = false;
    private volatile int camIndex = -1;
    private volatile boolean camTeleported = false;
    private volatile int framesSinceTeleport = 0;
    private final List<String> capturedFiles = new ArrayList<>();

    public static class CameraSpec {
        public String name;
        public double x, y, z;
        public float yaw, pitch;
        public float fov = 70.0f;
        public long time = 6000L;
        public int wait_frames = 25;
    }

    public static class RenderRequest {
        public String schematic;
        public int[] origin = new int[]{0, 4, 0};
        public int[] clear_box = new int[]{-2, 4, -2, 33, 36, 33};
        public String out_dir;
        public List<CameraSpec> cameras = new ArrayList<>();
    }

    @Mod.EventHandler
    public void init(FMLInitializationEvent event) {
        String dirProp = System.getProperty("gtnh.bridge.dir", "render_bridge");
        bridgeDir = new File(dirProp);
        bridgeDir.mkdirs();
        FMLCommonHandler.instance().bus().register(this);
        System.out.println("[RenderBridge] Initialized. bridgeDir=" + bridgeDir.getAbsolutePath());
    }

    // -----------------------------------------------------------------------
    // Reflection helpers (SRG + MCP fallback)
    // -----------------------------------------------------------------------
    private static Field findField(Class<?> cls, String... names) throws Exception {
        for (Class<?> c = cls; c != null; c = c.getSuperclass()) {
            for (String n : names) {
                try {
                    Field f = c.getDeclaredField(n);
                    f.setAccessible(true);
                    return f;
                } catch (NoSuchFieldException ignored) {}
            }
        }
        throw new NoSuchFieldException("None of " + java.util.Arrays.toString(names) + " on " + cls.getName());
    }

    private static Method findMethod(Class<?> cls, Class<?>[] params, String... names) throws Exception {
        for (Class<?> c = cls; c != null; c = c.getSuperclass()) {
            for (String n : names) {
                try {
                    Method m = c.getDeclaredMethod(n, params);
                    m.setAccessible(true);
                    return m;
                } catch (NoSuchMethodException ignored) {}
            }
        }
        throw new NoSuchMethodException("None of " + java.util.Arrays.toString(names) + " on " + cls.getName());
    }

    private static Object getMinecraft() throws Exception {
        Class<?> mcCls = Class.forName("net.minecraft.client.Minecraft");
        return findMethod(mcCls, new Class<?>[0], "func_71410_x", "getMinecraft").invoke(null);
    }

    private static Object getServerWorld0() throws Exception {
        Class<?> srvCls = Class.forName("net.minecraft.server.MinecraftServer");
        Object srv = findMethod(srvCls, new Class<?>[0], "func_71276_C", "getServer").invoke(null);
        if (srv == null) return null;
        Object[] worlds = (Object[]) findField(srvCls, "field_71305_c", "worldServers").get(srv);
        if (worlds == null || worlds.length == 0) return null;
        return worlds[0];
    }

    // -----------------------------------------------------------------------
    // Client Tick: auto-launch render_studio & poll request.json
    // -----------------------------------------------------------------------
    @SubscribeEvent
    public void onClientTick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        try {
            Object mc = getMinecraft();
            Class<?> mcCls = mc.getClass();
            Object world = findField(mcCls, "field_71441_e", "theWorld").get(mc);
            Object player = findField(mcCls, "field_71439_g", "thePlayer").get(mc);
            Object screen = findField(mcCls, "field_71462_r", "currentScreen").get(mc);
            Object settings = findField(mcCls, "field_71474_y", "gameSettings").get(mc);

            // 1. Auto-launch render_studio once main menu appears
            if (!launchedWorld && world == null && screen != null) {
                String sname = screen.getClass().getName();
                if (sname.contains("GuiMainMenu") || sname.contains("GuiCustom")) {
                    mainMenuTicks++;
                    if (mainMenuTicks >= 20) {
                        launchedWorld = true;
                        System.out.println("[RenderBridge] Main menu detected (" + sname + "). Launching render_studio...");
                        Class<?> wsCls = Class.forName("net.minecraft.world.WorldSettings");
                        Object worldSettings = null;
                        File saveDir = new File(new File("saves"), "render_studio");
                        if (!saveDir.exists()) {
                            Class<?> gtCls = Class.forName("net.minecraft.world.WorldSettings$GameType");
                            Class<?> wtCls = Class.forName("net.minecraft.world.WorldType");
                            Object creative = findMethod(wsCls, new Class<?>[]{int.class}, "func_77161_a", "getGameTypeById").invoke(null, 1);
                            Object flat = findField(wtCls, "field_77138_c", "FLAT").get(null);
                            worldSettings = wsCls.getConstructor(long.class, gtCls, boolean.class, boolean.class, wtCls)
                                    .newInstance(42L, creative, false, false, flat);
                            findMethod(wsCls, new Class<?>[0], "func_77159_a", "enableCommands").invoke(worldSettings);
                            findMethod(wsCls, new Class<?>[]{String.class}, "func_82750_a").invoke(worldSettings, "2;7,2x3,2;1;");
                            System.out.println("[RenderBridge] Creating new native superflat creative world render_studio");
                        }
                        Method launch = findMethod(mcCls, new Class<?>[]{String.class, String.class, wsCls},
                                "func_71371_a", "launchIntegratedServer");
                        launch.invoke(mc, "render_studio", "render_studio", worldSettings);
                    }
                }
                return;
            }

            if (world == null || player == null) return;

            // Close any pause/intro screen so world renders cleanly
            if (screen != null) {
                Class<?> guiCls = Class.forName("net.minecraft.client.gui.GuiScreen");
                findMethod(mcCls, new Class<?>[]{guiCls}, "func_147108_a", "displayGuiScreen").invoke(mc, (Object) null);
            }

            // 2. Write ready.json once in-world
            if (!wroteReady) {
                wroteReady = true;
                writeJson(new File(bridgeDir, "ready.json"), mapOf("ready", true, "world", "render_studio"));
                System.out.println("[RenderBridge] World render_studio loaded and ready!");
            }

            // 3. Poll request.json if idle
            if (activeReq == null) {
                File reqFile = new File(bridgeDir, "request.json");
                if (reqFile.exists()) {
                    try (InputStreamReader r = new InputStreamReader(new FileInputStream(reqFile), StandardCharsets.UTF_8)) {
                        RenderRequest req = GSON.fromJson(r, RenderRequest.class);
                        if (req != null && req.cameras != null && !req.cameras.isEmpty()) {
                            capturedFiles.clear();
                            pasteDone = (req.schematic == null || req.schematic.isEmpty());
                            camIndex = 0;
                            camTeleported = false;
                            framesSinceTeleport = 0;
                            activeReq = req;
                            // Uncap FPS during active render job
                            findField(settings.getClass(), "field_74350_i", "limitFramerate").setInt(settings, 60);
                            System.out.println("[RenderBridge] Started job: " + req.schematic + " (" + req.cameras.size() + " cameras)");
                        }
                    }
                } else {
                    // Idle: throttle framerate to save CPU
                    findField(settings.getClass(), "field_74350_i", "limitFramerate").setInt(settings, 5);
                }
                return;
            }

            // 4. Keep client camera settings pinned during capture
            if (pasteDone && camIndex >= 0 && camIndex < activeReq.cameras.size()) {
                CameraSpec cam = activeReq.cameras.get(camIndex);
                findField(settings.getClass(), "field_74319_N", "hideGUI").setBoolean(settings, true);
                findField(settings.getClass(), "field_74320_O", "thirdPersonView").setInt(settings, 0);
                findField(settings.getClass(), "field_74334_X", "fovSetting").setFloat(settings, cam.fov);
                // Keep client player flying & locked to target pose
                Object caps = findField(player.getClass(), "field_71075_bZ", "capabilities").get(player);
                findField(caps.getClass(), "field_75101_c", "allowFlying").setBoolean(caps, true);
                findField(caps.getClass(), "field_75100_b", "isFlying").setBoolean(caps, true);
                Method setLoc = findMethod(player.getClass(),
                        new Class<?>[]{double.class, double.class, double.class, float.class, float.class},
                        "func_70080_a", "setLocationAndAngles");
                // In 1.7.10, EntityClientPlayerMP.posY is eye height (feet + 1.62)
                setLoc.invoke(player, cam.x, cam.y, cam.z, cam.yaw, cam.pitch);
            }
        } catch (Throwable t) {
            t.printStackTrace();
        }
    }

    // -----------------------------------------------------------------------
    // Server Tick: paste schematic & teleport player + set time/weather
    // -----------------------------------------------------------------------
    @SubscribeEvent
    public void onServerTick(TickEvent.ServerTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        RenderRequest req = activeReq;
        if (req == null) return;
        try {
            Object world = getServerWorld0();
            if (world == null) return;

            if (!pasteDone) {
                pasteSchematic(world, req);
                pasteDone = true;
                System.out.println("[RenderBridge] Schematic pasted successfully.");
                return;
            }

            if (camIndex >= 0 && camIndex < req.cameras.size() && !camTeleported) {
                CameraSpec cam = req.cameras.get(camIndex);
                // Set time & clear weather
                findMethod(world.getClass(), new Class<?>[]{long.class}, "func_72877_b", "setWorldTime").invoke(world, cam.time);
                Object wInfo = findMethod(world.getClass(), new Class<?>[0], "func_72912_H", "getWorldInfo").invoke(world);
                findMethod(wInfo.getClass(), new Class<?>[]{boolean.class}, "func_76084_b", "setRaining").invoke(wInfo, false);
                findMethod(wInfo.getClass(), new Class<?>[]{boolean.class}, "func_76069_a", "setThundering").invoke(wInfo, false);

                // Teleport server player
                List<?> players = (List<?>) findField(world.getClass(), "field_73010_i", "playerEntities").get(world);
                if (players != null && !players.isEmpty()) {
                    Object mp = players.get(0);
                    Object caps = findField(mp.getClass(), "field_71075_bZ", "capabilities").get(mp);
                    findField(caps.getClass(), "field_75101_c", "allowFlying").setBoolean(caps, true);
                    findField(caps.getClass(), "field_75100_b", "isFlying").setBoolean(caps, true);
                    Object netHandler = findField(mp.getClass(), "field_71135_a", "playerNetServerHandler").get(mp);
                    findMethod(netHandler.getClass(),
                            new Class<?>[]{double.class, double.class, double.class, float.class, float.class},
                            "func_147364_a", "setPlayerLocation")
                            .invoke(netHandler, cam.x, cam.y - 1.62, cam.z, cam.yaw, cam.pitch);
                }
                framesSinceTeleport = 0;
                camTeleported = true;
                System.out.println("[RenderBridge] Positioned camera '" + cam.name + "' at ("
                        + cam.x + "," + cam.y + "," + cam.z + ") yaw=" + cam.yaw + " pitch=" + cam.pitch + " time=" + cam.time);
            }
        } catch (Throwable t) {
            t.printStackTrace();
            failJob("Server error: " + t);
        }
    }

    // -----------------------------------------------------------------------
    // Render Tick: wait N rendered frames, then capture screenshot!
    // -----------------------------------------------------------------------
    @SubscribeEvent
    public void onRenderTick(TickEvent.RenderTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        RenderRequest req = activeReq;
        if (req == null || !pasteDone || !camTeleported) return;
        if (camIndex < 0 || camIndex >= req.cameras.size()) return;

        try {
            CameraSpec cam = req.cameras.get(camIndex);
            framesSinceTeleport++;
            if (framesSinceTeleport < Math.max(10, cam.wait_frames)) {
                return;
            }

            Object mc = getMinecraft();
            Class<?> mcCls = mc.getClass();
            int w = findField(mcCls, "field_71443_c", "displayWidth").getInt(mc);
            int h = findField(mcCls, "field_71440_d", "displayHeight").getInt(mc);
            Object fb = findMethod(mcCls, new Class<?>[0], "func_147110_a", "getFramebuffer").invoke(mc);

            File outDir = new File(req.out_dir);
            outDir.mkdirs();
            String fname = cam.name + ".png";
            Class<?> shCls = Class.forName("net.minecraft.util.ScreenShotHelper");
            Class<?> fbCls = Class.forName("net.minecraft.client.shader.Framebuffer");
            Method save = findMethod(shCls, new Class<?>[]{File.class, String.class, int.class, int.class, fbCls},
                    "func_148259_a", "saveScreenshot");
            save.invoke(null, outDir, fname, w, h, fb);

            File saved = new File(new File(outDir, "screenshots"), fname);
            capturedFiles.add(saved.getAbsolutePath());
            System.out.println("[RenderBridge] Captured " + saved.getAbsolutePath() + " after " + framesSinceTeleport + " frames.");

            camIndex++;
            camTeleported = false;
            framesSinceTeleport = 0;

            if (camIndex >= req.cameras.size()) {
                // Job complete!
                File reqFile = new File(bridgeDir, "request.json");
                reqFile.delete();
                writeJson(new File(bridgeDir, "response.json"),
                        mapOf("ok", true, "images", new ArrayList<>(capturedFiles)));
                activeReq = null;
                System.out.println("[RenderBridge] Job finished (" + capturedFiles.size() + " images).");
            }
        } catch (Throwable t) {
            t.printStackTrace();
            failJob("Render error: " + t);
        }
    }

    private void pasteSchematic(Object world, RenderRequest req) throws Exception {
        Class<?> blockCls = Class.forName("net.minecraft.block.Block");
        Method setBlock = findMethod(world.getClass(),
                new Class<?>[]{int.class, int.class, int.class, blockCls, int.class, int.class},
                "func_147465_d", "setBlock");
        Object blockReg = GameData.getBlockRegistry();
        Method regGetObj = findMethod(blockReg.getClass(), new Class<?>[]{String.class}, "func_82594_a", "getObject");
        Method regGetById = findMethod(blockReg.getClass(), new Class<?>[]{int.class}, "func_148754_a", "getObjectById");
        Object air = regGetObj.invoke(blockReg, "minecraft:air");

        // Clear build pad
        int[] cb = req.clear_box;
        if (cb != null && cb.length == 6) {
            for (int y = cb[1]; y <= cb[4]; y++) {
                for (int z = cb[2]; z <= cb[5]; z++) {
                    for (int x = cb[0]; x <= cb[3]; x++) {
                        setBlock.invoke(world, x, y, z, air, 0, 2);
                    }
                }
            }
        }

        // Read gzipped .schematic NBT
        Class<?> cstCls = Class.forName("net.minecraft.nbt.CompressedStreamTools");
        Method readComp = findMethod(cstCls, new Class<?>[]{InputStream.class}, "func_74796_a", "readCompressed");
        Object root;
        try (FileInputStream fis = new FileInputStream(req.schematic)) {
            root = readComp.invoke(null, fis);
        }
        Class<?> nbtCls = root.getClass();
        Method getShort = findMethod(nbtCls, new Class<?>[]{String.class}, "func_74765_d", "getShort");
        Method getByteArray = findMethod(nbtCls, new Class<?>[]{String.class}, "func_74770_j", "getByteArray");
        Method getCompound = findMethod(nbtCls, new Class<?>[]{String.class}, "func_74775_l", "getCompoundTag");
        Method getInt = findMethod(nbtCls, new Class<?>[]{String.class}, "func_74762_e", "getInteger");
        Method hasKey = findMethod(nbtCls, new Class<?>[]{String.class}, "func_74764_b", "hasKey");
        Method keySet = findMethod(nbtCls, new Class<?>[0], "func_150296_c");

        int width = ((Short) getShort.invoke(root, "Width")) & 0xFFFF;
        int height = ((Short) getShort.invoke(root, "Height")) & 0xFFFF;
        int length = ((Short) getShort.invoke(root, "Length")) & 0xFFFF;
        byte[] blocks = (byte[]) getByteArray.invoke(root, "Blocks");
        byte[] data = (byte[]) getByteArray.invoke(root, "Data");
        byte[] addBlocks = (Boolean) hasKey.invoke(root, "AddBlocks")
                ? (byte[]) getByteArray.invoke(root, "AddBlocks") : null;

        // Resolve SchematicaMapping id -> Block
        Map<Integer, Object> idToBlock = new HashMap<>();
        if ((Boolean) hasKey.invoke(root, "SchematicaMapping")) {
            Object mapping = getCompound.invoke(root, "SchematicaMapping");
            Set<?> names = (Set<?>) keySet.invoke(mapping);
            for (Object nameObj : names) {
                String name = String.valueOf(nameObj);
                int id = (Integer) getInt.invoke(mapping, name);
                Object blk = regGetObj.invoke(blockReg, name);
                if (blk != null) idToBlock.put(id, blk);
            }
        }

        int ox = req.origin[0], oy = req.origin[1], oz = req.origin[2];
        for (int y = 0; y < height; y++) {
            for (int z = 0; z < length; z++) {
                for (int x = 0; x < width; x++) {
                    int idx = x + (y * length + z) * width;
                    int bid = blocks[idx] & 0xFF;
                    if (addBlocks != null) {
                        int pair = addBlocks[idx >> 1] & 0xFF;
                        int high = ((idx & 1) == 0) ? (pair >> 4) : (pair & 0x0F);
                        bid |= (high << 8);
                    }
                    int meta = data[idx] & 0xFF;
                    Object blk = idToBlock.get(bid);
                    if (blk == null) blk = regGetById.invoke(blockReg, bid);
                    if (blk != null) {
                        setBlock.invoke(world, ox + x, oy + y, oz + z, blk, meta, 2);
                    }
                }
            }
        }
    }

    private void failJob(String err) {
        try {
            new File(bridgeDir, "request.json").delete();
            writeJson(new File(bridgeDir, "response.json"), mapOf("ok", false, "error", err));
        } catch (Exception ignored) {}
        activeReq = null;
    }

    private static Map<String, Object> mapOf(Object... kv) {
        Map<String, Object> m = new HashMap<>();
        for (int i = 0; i < kv.length; i += 2) m.put(String.valueOf(kv[i]), kv[i + 1]);
        return m;
    }

    private static void writeJson(File f, Object obj) throws Exception {
        File tmp = new File(f.getParentFile(), f.getName() + ".tmp");
        try (OutputStreamWriter w = new OutputStreamWriter(new FileOutputStream(tmp), StandardCharsets.UTF_8)) {
            GSON.toJson(obj, w);
        }
        tmp.renameTo(f);
    }
}
