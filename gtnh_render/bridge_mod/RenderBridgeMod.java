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
    private volatile int postPasteTicks = 0;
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
        public String action = "render";
        public String dump_out;
        public String schematic;
        public int[] origin = new int[]{0, 4, 0};
        public int[] clear_box = new int[]{-2, 4, -2, 33, 36, 33};
        public boolean skip_air = false;
        public int post_paste_ticks = 10;
        public String out_dir;
        public List<CameraSpec> cameras = new ArrayList<>();
    }

    private String worldName = "render_studio";

    @Mod.EventHandler
    public void init(FMLInitializationEvent event) {
        String dirProp = System.getProperty("gtnh.bridge.dir", "render_bridge");
        worldName = System.getProperty("gtnh.bridge.world", "render_studio");
        bridgeDir = new File(dirProp);
        bridgeDir.mkdirs();
        FMLCommonHandler.instance().bus().register(this);
        System.out.println("[RenderBridge] Initialized. bridgeDir=" + bridgeDir.getAbsolutePath() + " world=" + worldName);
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
                        System.out.println("[RenderBridge] Main menu detected (" + sname + "). Launching " + worldName + "...");
                        Class<?> wsCls = Class.forName("net.minecraft.world.WorldSettings");
                        Object worldSettings = null;
                        File saveDir = new File(new File("saves"), worldName);
                        if (!saveDir.exists()) {
                            Class<?> gtCls = Class.forName("net.minecraft.world.WorldSettings$GameType");
                            Class<?> wtCls = Class.forName("net.minecraft.world.WorldType");
                            Object creative = findMethod(wsCls, new Class<?>[]{int.class}, "func_77161_a", "getGameTypeById").invoke(null, 1);
                            Object flat = findField(wtCls, "field_77138_c", "FLAT").get(null);
                            worldSettings = wsCls.getConstructor(long.class, gtCls, boolean.class, boolean.class, wtCls)
                                    .newInstance(42L, creative, false, false, flat);
                            findMethod(wsCls, new Class<?>[0], "func_77159_a", "enableCommands").invoke(worldSettings);
                            findMethod(wsCls, new Class<?>[]{String.class}, "func_82750_a").invoke(worldSettings, "2;7,2x3,2;1;");
                            System.out.println("[RenderBridge] Creating new native superflat creative world " + worldName);
                        }
                        Method launch = findMethod(mcCls, new Class<?>[]{String.class, String.class, wsCls},
                                "func_71371_a", "launchIntegratedServer");
                        launch.invoke(mc, worldName, worldName, worldSettings);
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
                writeJson(new File(bridgeDir, "ready.json"), mapOf("ready", true, "world", worldName));
                System.out.println("[RenderBridge] World " + worldName + " loaded and ready!");
            }

            // 3. Poll request.json if idle
            if (activeReq == null) {
                File reqFile = new File(bridgeDir, "request.json");
                if (reqFile.exists()) {
                    try (InputStreamReader r = new InputStreamReader(new FileInputStream(reqFile), StandardCharsets.UTF_8)) {
                        RenderRequest req = GSON.fromJson(r, RenderRequest.class);
                        if (req != null && "dump_blocks".equals(req.action)) {
                            String outPath = (req.dump_out != null && !req.dump_out.isEmpty())
                                    ? req.dump_out
                                    : new File(bridgeDir, "block_registry_dump.json").getAbsolutePath();
                            try {
                                int count = dumpBlockCatalog(new File(outPath));
                                reqFile.delete();
                                writeJson(new File(bridgeDir, "response.json"),
                                        mapOf("ok", true, "dump_out", new File(outPath).getAbsolutePath(), "count", count));
                                System.out.println("[RenderBridge] Dumped " + count + " block variants to " + outPath);
                            } catch (Throwable dumpErr) {
                                dumpErr.printStackTrace();
                                failJob("Dump error: " + dumpErr);
                            }
                            return;
                        }
                        if (req != null && req.cameras != null && !req.cameras.isEmpty()) {
                            capturedFiles.clear();
                            pasteDone = (req.schematic == null || req.schematic.isEmpty());
                            postPasteTicks = 0;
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
                postPasteTicks = 0;
                System.out.println("[RenderBridge] Schematic pasted successfully.");
                return;
            }

            if (postPasteTicks < Math.max(0, req.post_paste_ticks)) {
                postPasteTicks++;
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
                    findField(caps.getClass(), "field_75098_d", "isCreativeMode").setBoolean(caps, true);
                    try {
                        findMethod(mp.getClass(), new Class<?>[0], "func_71016_p", "sendPlayerAbilities").invoke(mp);
                    } catch (Throwable ignored) {}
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
        Class<?> teCls = Class.forName("net.minecraft.tileentity.TileEntity");
        Method setBlock = findMethod(world.getClass(),
                new Class<?>[]{int.class, int.class, int.class, blockCls, int.class, int.class},
                "func_147465_d", "setBlock");
        Method removeTile = findMethod(world.getClass(),
                new Class<?>[]{int.class, int.class, int.class},
                "func_147475_p", "removeTileEntity");
        Method setTile = findMethod(world.getClass(),
                new Class<?>[]{int.class, int.class, int.class, teCls},
                "func_147455_a", "setTileEntity");
        Method markForUpdate = findMethod(world.getClass(),
                new Class<?>[]{int.class, int.class, int.class},
                "func_147471_g", "markBlockForUpdate");

        Object blockReg = GameData.getBlockRegistry();
        Method regGetObj = findMethod(blockReg.getClass(), new Class<?>[]{String.class}, "func_82594_a", "getObject");
        Method regGetById = findMethod(blockReg.getClass(), new Class<?>[]{int.class}, "func_148754_a", "getObjectById");
        Object air = regGetObj.invoke(blockReg, "minecraft:air");

        // Clear build pad (remove old TileEntities first so multiparts/TEs never linger)
        int[] cb = req.clear_box;
        if (cb != null && cb.length == 6) {
            for (int y = cb[1]; y <= cb[4]; y++) {
                for (int z = cb[2]; z <= cb[5]; z++) {
                    for (int x = cb[0]; x <= cb[3]; x++) {
                        removeTile.invoke(world, x, y, z);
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
        Method getString = findMethod(nbtCls, new Class<?>[]{String.class}, "func_74779_i", "getString");
        Method setInt = findMethod(nbtCls, new Class<?>[]{String.class, int.class}, "func_74768_a", "setInteger");
        Method getTagList = findMethod(nbtCls, new Class<?>[]{String.class, int.class}, "func_150295_c", "getTagList");
        Method hasKey = findMethod(nbtCls, new Class<?>[]{String.class}, "func_74764_b", "hasKey");
        Method keySet = findMethod(nbtCls, new Class<?>[0], "func_150296_c");

        int width = ((Short) getShort.invoke(root, "Width")) & 0xFFFF;
        int height = ((Short) getShort.invoke(root, "Height")) & 0xFFFF;
        int length = ((Short) getShort.invoke(root, "Length")) & 0xFFFF;
        byte[] blocks = (byte[]) getByteArray.invoke(root, "Blocks");
        byte[] data = (byte[]) getByteArray.invoke(root, "Data");
        byte[] dataHigh = (Boolean) hasKey.invoke(root, "DataHigh")
                ? (byte[]) getByteArray.invoke(root, "DataHigh") : null;
        byte[] addBlocks = (Boolean) hasKey.invoke(root, "AddBlocks")
                ? (byte[]) getByteArray.invoke(root, "AddBlocks") : null;
        byte[] addBlocksHigh = (Boolean) hasKey.invoke(root, "AddBlocksHigh")
                ? (byte[]) getByteArray.invoke(root, "AddBlocksHigh") : null;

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
                    if (addBlocksHigh != null) {
                        bid |= ((addBlocksHigh[idx] & 0xFF) << 12);
                    }
                    if (req.skip_air && bid == 0) {
                        continue;
                    }
                    int meta = data[idx] & 0xFF;
                    if (dataHigh != null) {
                        meta |= ((dataHigh[idx] & 0xFF) << 8);
                    }
                    Object blk = idToBlock.get(bid);
                    if (blk == null) blk = regGetById.invoke(blockReg, bid);
                    if (blk != null) {
                        setBlock.invoke(world, ox + x, oy + y, oz + z, blk, meta, 2);
                    }
                }
            }
        }

        // Paste TileEntities (ForgeMultipart, ArchitectureCraft, Carpenter's Blocks, EnderIO, GT, etc.)
        if ((Boolean) hasKey.invoke(root, "TileEntities")) {
            Object teList = getTagList.invoke(root, "TileEntities", 10);
            Method tagCount = findMethod(teList.getClass(), new Class<?>[0], "func_74745_c", "tagCount");
            Method getAt = findMethod(teList.getClass(), new Class<?>[]{int.class}, "func_150305_b", "getCompoundTagAt");
            Method createTE = findMethod(teCls, new Class<?>[]{nbtCls}, "func_145827_c", "createAndLoadEntity");
            Field fX = findField(teCls, "field_145851_c", "xCoord");
            Field fY = findField(teCls, "field_145848_d", "yCoord");
            Field fZ = findField(teCls, "field_145849_e", "zCoord");

            int nTe = (Integer) tagCount.invoke(teList);
            int pastedTe = 0;
            for (int i = 0; i < nTe; i++) {
                try {
                    Object teTag = getAt.invoke(teList, i);
                    String tid = String.valueOf(getString.invoke(teTag, "id"));
                    int wx = ox + (Integer) getInt.invoke(teTag, "x");
                    int wy = oy + (Integer) getInt.invoke(teTag, "y");
                    int wz = oz + (Integer) getInt.invoke(teTag, "z");
                    setInt.invoke(teTag, "x", wx);
                    setInt.invoke(teTag, "y", wy);
                    setInt.invoke(teTag, "z", wz);

                    if ((Boolean) hasKey.invoke(teTag, "cbAttrList")) {
                        remapCarpentersUniqueIds(teTag, nbtCls);
                    }

                    Object te;
                    if ("savedMultipart".equals(tid)) {
                        Class<?> fmpCls = Class.forName("codechicken.multipart.TileMultipart");
                        Method fmpCreate = fmpCls.getMethod("createFromNBT", nbtCls);
                        te = fmpCreate.invoke(null, teTag);
                    } else {
                        te = createTE.invoke(null, teTag);
                    }

                    if (te != null) {
                        fX.setInt(te, wx);
                        fY.setInt(te, wy);
                        fZ.setInt(te, wz);
                        setTile.invoke(world, wx, wy, wz, te);
                        markForUpdate.invoke(world, wx, wy, wz);
                        if ("savedMultipart".equals(tid)) {
                            try {
                                Class<?> mhCls = Class.forName("codechicken.multipart.MultipartHelper");
                                Class<?> worldCls = Class.forName("net.minecraft.world.World");
                                Class<?> fmpCls = Class.forName("codechicken.multipart.TileMultipart");
                                mhCls.getMethod("sendDescPacket", worldCls, fmpCls).invoke(null, world, te);
                            } catch (Throwable ignored) {}
                        }
                        pastedTe++;
                    }
                } catch (Throwable teErr) {
                    System.err.println("[RenderBridge] Warning: failed to paste TileEntity #" + i + ": " + teErr);
                }
            }
            if (nTe > 0) {
                System.out.println("[RenderBridge] Pasted " + pastedTe + "/" + nTe + " TileEntities.");
            }
        }
    }

    private void remapCarpentersUniqueIds(Object teTag, Class<?> nbtCls) {
        try {
            Method getTagList = findMethod(nbtCls, new Class<?>[]{String.class, int.class}, "func_150295_c", "getTagList");
            Method getString = findMethod(nbtCls, new Class<?>[]{String.class}, "func_74779_i", "getString");
            Method removeTag = findMethod(nbtCls, new Class<?>[]{String.class}, "func_82580_o", "removeTag");
            Method setShort = findMethod(nbtCls, new Class<?>[]{String.class, short.class}, "func_74777_a", "setShort");
            Method hasKey = findMethod(nbtCls, new Class<?>[]{String.class}, "func_74764_b", "hasKey");
            Class<?> nbtBaseCls = Class.forName("net.minecraft.nbt.NBTBase");
            Method getTag = findMethod(nbtCls, new Class<?>[]{String.class}, "func_74781_a", "getTag");
            Method setTag = findMethod(nbtCls, new Class<?>[]{String.class, nbtBaseCls}, "func_74782_a", "setTag");

            Object attrs = getTagList.invoke(teTag, "cbAttrList", 10);
            Method tagCount = findMethod(attrs.getClass(), new Class<?>[0], "func_74745_c", "tagCount");
            Method getAt = findMethod(attrs.getClass(), new Class<?>[]{int.class}, "func_150305_b", "getCompoundTagAt");

            Object itemReg = GameData.getItemRegistry();
            Method itemGet = findMethod(itemReg.getClass(), new Class<?>[]{String.class}, "func_82594_a", "getObject");
            Class<?> itemCls = Class.forName("net.minecraft.item.Item");
            Class<?> stackCls = Class.forName("net.minecraft.item.ItemStack");
            Method stackWrite = findMethod(stackCls, new Class<?>[]{nbtCls}, "func_77955_b", "writeToNBT");

            int n = (Integer) tagCount.invoke(attrs);
            for (int i = 0; i < n; i++) {
                Object attr = getAt.invoke(attrs, i);
                String uid = String.valueOf(getString.invoke(attr, "cbUniqueId"));
                if (uid == null || uid.isEmpty()) continue;
                Object item = itemGet.invoke(itemReg, uid);
                removeTag.invoke(attr, "idExt");
                if (item == null) {
                    setShort.invoke(attr, "id", (short) 0);
                    continue;
                }
                Object stack = stackCls.getConstructor(itemCls).newInstance(item);
                Object tmp = nbtCls.getConstructor().newInstance();
                stackWrite.invoke(stack, tmp);
                setTag.invoke(attr, "id", getTag.invoke(tmp, "id"));
                if ((Boolean) hasKey.invoke(tmp, "idExt")) {
                    setTag.invoke(attr, "idExt", getTag.invoke(tmp, "idExt"));
                }
            }
        } catch (Throwable ignored) {}
    }

    private int dumpBlockCatalog(File outFile) throws Exception {
        Object blockReg = GameData.getBlockRegistry();
        Method getKeys = findMethod(blockReg.getClass(), new Class<?>[0], "func_148742_b", "getKeys");
        Method regGetObj = findMethod(blockReg.getClass(), new Class<?>[]{String.class}, "func_82594_a", "getObject");
        Method regGetName = findMethod(blockReg.getClass(), new Class<?>[]{Object.class}, "func_148750_c", "getNameForObject");

        Class<?> blockCls = Class.forName("net.minecraft.block.Block");
        Class<?> itemCls = Class.forName("net.minecraft.item.Item");
        Class<?> stackCls = Class.forName("net.minecraft.item.ItemStack");
        Class<?> tabCls = Class.forName("net.minecraft.creativetab.CreativeTabs");
        Class<?> iconCls = Class.forName("net.minecraft.util.IIcon");

        Method mIsOpaque = findMethod(blockCls, new Class<?>[0], "func_149662_c", "isOpaqueCube");
        Method mLightVal = findMethod(blockCls, new Class<?>[0], "func_149750_m", "getLightValue");
        Method mHasTE = findMethod(blockCls, new Class<?>[]{int.class}, "hasTileEntity");
        Method mGetIcon = findMethod(blockCls, new Class<?>[]{int.class, int.class}, "func_149691_a", "getIcon");
        Method mLocName = findMethod(blockCls, new Class<?>[0], "func_149732_F", "getLocalizedName");
        Method mRenderType = findMethod(blockCls, new Class<?>[0], "func_149645_b", "getRenderType");
        Method mSubBlocks = findMethod(blockCls, new Class<?>[]{itemCls, tabCls, List.class}, "func_149666_a", "getSubBlocks");
        Method mBlockTab = findMethod(blockCls, new Class<?>[0], "func_149708_J", "getCreativeTabToDisplayOn");
        Field fHardness = findField(blockCls, "field_149782_v", "blockHardness");
        Method mItemFromBlock = findMethod(itemCls, new Class<?>[]{blockCls}, "func_150898_a", "getItemFromBlock");
        Method mItemTab = findMethod(itemCls, new Class<?>[0], "func_77640_w", "getCreativeTab");
        Method mStackDamage = findMethod(stackCls, new Class<?>[0], "func_77960_j", "getItemDamage");
        Method mStackName = findMethod(stackCls, new Class<?>[0], "func_82833_r", "getDisplayName");
        Method mIconName = findMethod(iconCls, new Class<?>[0], "func_94215_i", "getIconName");

        // Optional NEI ItemInfo.isHidden(ItemStack)
        Method mNeiIsHidden = null;
        try {
            Class<?> neiInfoCls = Class.forName("codechicken.nei.api.ItemInfo");
            mNeiIsHidden = neiInfoCls.getMethod("isHidden", stackCls);
        } catch (Throwable ignored) {}

        // Collect all block keys that have a known survival crafting/processing/carving recipe
        Set<String> craftableKeys = collectCraftableBlocks(blockReg, regGetName, blockCls, itemCls, stackCls);
        System.out.println("[RenderBridge] Collected " + craftableKeys.size() + " craftable block recipe keys.");

        Set<?> rawKeys = (Set<?>) getKeys.invoke(blockReg);
        List<String> sortedKeys = new ArrayList<>();
        for (Object k : rawKeys) sortedKeys.add(String.valueOf(k));
        java.util.Collections.sort(sortedKeys);

        List<Map<String, Object>> entries = new ArrayList<>();
        for (String mcName : sortedKeys) {
            Object blk;
            try {
                blk = regGetObj.invoke(blockReg, mcName);
            } catch (Throwable t) {
                continue;
            }
            if (blk == null) continue;

            boolean opaque = true;
            int light = 0;
            int renderType = 0;
            float hardness = 1.0f;
            boolean inCreativeTab = false;
            String baseName = mcName;
            try { opaque = (Boolean) mIsOpaque.invoke(blk); } catch (Throwable ignored) {}
            try { light = (Integer) mLightVal.invoke(blk); } catch (Throwable ignored) {}
            try { renderType = (Integer) mRenderType.invoke(blk); } catch (Throwable ignored) {}
            try { hardness = fHardness.getFloat(blk); } catch (Throwable ignored) {}
            try { inCreativeTab = (mBlockTab.invoke(blk) != null); } catch (Throwable ignored) {}
            try {
                String ln = String.valueOf(mLocName.invoke(blk));
                if (ln != null && !ln.isEmpty() && !ln.endsWith(".name")) baseName = ln;
            } catch (Throwable ignored) {}

            String shape = inferShape(blk, mcName, renderType);
            String clsName = blk.getClass().getName();
            boolean unbreakable = (hardness < 0.0f);

            // Discover valid metadata variants via getSubBlocks
            Object item = null;
            try { item = mItemFromBlock.invoke(null, blk); } catch (Throwable ignored) {}
            boolean hasItem = (item != null);
            if (!inCreativeTab && item != null) {
                try { inCreativeTab = (mItemTab.invoke(item) != null); } catch (Throwable ignored) {}
            }

            Map<Integer, String> metaNames = new java.util.TreeMap<>();
            Map<Integer, Object> metaStacks = new HashMap<>();
            try {
                if (item != null) {
                    List<Object> subList = new ArrayList<>();
                    mSubBlocks.invoke(blk, item, null, subList);
                    for (Object st : subList) {
                        if (st == null) continue;
                        try {
                            int m = (Integer) mStackDamage.invoke(st);
                            if (m < 0 || m > 15) continue;
                            String dn = String.valueOf(mStackName.invoke(st));
                            if (dn == null || dn.isEmpty()) dn = baseName;
                            metaNames.putIfAbsent(m, dn);
                            metaStacks.putIfAbsent(m, st);
                        } catch (Throwable ignored) {}
                    }
                }
            } catch (Throwable ignored) {}
            if (metaNames.isEmpty()) {
                metaNames.put(0, baseName);
                if (item != null) {
                    try {
                        Object st0 = stackCls.getConstructor(itemCls, int.class, int.class).newInstance(item, 1, 0);
                        metaStacks.put(0, st0);
                    } catch (Throwable ignored) {}
                }
            }

            for (Map.Entry<Integer, String> me : metaNames.entrySet()) {
                int meta = me.getKey();
                String label = me.getValue();
                boolean hasTE = false;
                try { hasTE = (Boolean) mHasTE.invoke(blk, meta); } catch (Throwable ignored) {}

                boolean neiHidden = false;
                if (mNeiIsHidden != null) {
                    Object st = metaStacks.get(meta);
                    if (st != null) {
                        try { neiHidden = (Boolean) mNeiIsHidden.invoke(null, st); } catch (Throwable ignored) {}
                    }
                }
                boolean hasRecipe = craftableKeys.contains(mcName + ":" + meta)
                        || craftableKeys.contains(mcName + ":*");

                String iconSide = "";
                String iconTop = "";
                try {
                    Object ic = mGetIcon.invoke(blk, 2, meta);
                    if (ic != null) iconSide = String.valueOf(mIconName.invoke(ic));
                } catch (Throwable ignored) {}
                try {
                    Object ic = mGetIcon.invoke(blk, 1, meta);
                    if (ic != null) iconTop = String.valueOf(mIconName.invoke(ic));
                } catch (Throwable ignored) {}
                if (iconSide == null || "null".equals(iconSide)) iconSide = "";
                if (iconTop == null || "null".equals(iconTop)) iconTop = "";

                Map<String, Object> row = new java.util.LinkedHashMap<>();
                row.put("mc_name", mcName);
                row.put("meta", meta);
                row.put("label", label);
                row.put("shape", shape);
                row.put("occludes", opaque);
                row.put("light", Math.max(0, Math.min(15, light)));
                row.put("has_tile_entity", hasTE);
                row.put("has_item", hasItem);
                row.put("in_creative_tab", inCreativeTab);
                row.put("unbreakable", unbreakable);
                row.put("nei_hidden", neiHidden);
                row.put("has_recipe", hasRecipe);
                row.put("render_type", renderType);
                if (!iconSide.isEmpty()) row.put("icon_side", iconSide);
                if (!iconTop.isEmpty() && !iconTop.equals(iconSide)) row.put("icon_top", iconTop);
                row.put("java_class", clsName);
                entries.add(row);
            }
        }

        if (outFile.getParentFile() != null) outFile.getParentFile().mkdirs();
        Map<String, Object> doc = new java.util.LinkedHashMap<>();
        doc.put("format", "gtnh_block_dump_v1");
        doc.put("total_blocks", sortedKeys.size());
        doc.put("total_variants", entries.size());
        doc.put("craftable_recipe_keys", craftableKeys.size());
        doc.put("entries", entries);
        writeJson(outFile, doc);
        return entries.size();
    }

    private void addCraftableStack(
            Set<String> out,
            Object stack,
            Object blockReg,
            Method regGetName,
            Method mStackItem,
            Method mStackDamage,
            Method mBlockFromItem
    ) {
        if (stack == null) return;
        try {
            Object item = mStackItem.invoke(stack);
            if (item == null) return;
            Object blk = mBlockFromItem.invoke(null, item);
            if (blk == null) return;
            String name = String.valueOf(regGetName.invoke(blockReg, blk));
            if (name == null || name.isEmpty() || "minecraft:air".equals(name)) return;
            int dmg = (Integer) mStackDamage.invoke(stack);
            if (dmg == 32767) {
                out.add(name + ":*");
            } else if (dmg >= 0 && dmg <= 15) {
                out.add(name + ":" + dmg);
            }
        } catch (Throwable ignored) {}
    }

    private Set<String> collectCraftableBlocks(
            Object blockReg,
            Method regGetName,
            Class<?> blockCls,
            Class<?> itemCls,
            Class<?> stackCls
    ) {
        Set<String> out = new java.util.HashSet<>();
        Method mStackItem;
        Method mStackDamage;
        Method mBlockFromItem;
        try {
            mStackItem = findMethod(stackCls, new Class<?>[0], "func_77973_b", "getItem");
            mStackDamage = findMethod(stackCls, new Class<?>[0], "func_77960_j", "getItemDamage");
            mBlockFromItem = findMethod(blockCls, new Class<?>[]{itemCls}, "func_149634_a", "getBlockFromItem");
        } catch (Throwable t) {
            return out;
        }

        // 1. Vanilla & Forge CraftingManager
        try {
            Class<?> cmCls = Class.forName("net.minecraft.item.crafting.CraftingManager");
            Object cm = findMethod(cmCls, new Class<?>[0], "func_77594_a", "getInstance").invoke(null);
            List<?> recipes = (List<?>) findMethod(cmCls, new Class<?>[0], "func_77592_b", "getRecipeList").invoke(cm);
            Class<?> iRecipeCls = Class.forName("net.minecraft.item.crafting.IRecipe");
            Method mOut = findMethod(iRecipeCls, new Class<?>[0], "func_77571_b", "getRecipeOutput");
            for (Object r : recipes) {
                if (r == null) continue;
                try {
                    addCraftableStack(out, mOut.invoke(r), blockReg, regGetName, mStackItem, mStackDamage, mBlockFromItem);
                } catch (Throwable ignored) {}
            }
        } catch (Throwable ignored) {}

        // 2. FurnaceRecipes
        try {
            Class<?> frCls = Class.forName("net.minecraft.item.crafting.FurnaceRecipes");
            Object fr = findMethod(frCls, new Class<?>[0], "func_77602_a", "smelting").invoke(null);
            Map<?, ?> smMap = (Map<?, ?>) findMethod(frCls, new Class<?>[0], "func_77599_b", "getSmeltingList").invoke(fr);
            for (Object v : smMap.values()) {
                addCraftableStack(out, v, blockReg, regGetName, mStackItem, mStackDamage, mBlockFromItem);
            }
        } catch (Throwable ignored) {}

        // 3. Chisel Carving groups (all blocks in a chisel carving group are survival-chiselable)
        try {
            Class<?> carvingCls = Class.forName("team.chisel.carving.Carving");
            Object chiselReg = carvingCls.getField("chisel").get(null);
            Method mGroups = chiselReg.getClass().getMethod("getSortedGroupNames");
            Method mGetGroup = chiselReg.getClass().getMethod("getGroup", String.class);
            List<?> groups = (List<?>) mGroups.invoke(chiselReg);
            for (Object gName : groups) {
                try {
                    Object grp = mGetGroup.invoke(chiselReg, String.valueOf(gName));
                    if (grp == null) continue;
                    List<?> vars = (List<?>) grp.getClass().getMethod("getVariations").invoke(grp);
                    for (Object v : vars) {
                        if (v == null) continue;
                        Object blk = v.getClass().getMethod("getBlock").invoke(v);
                        int meta = (Integer) v.getClass().getMethod("getBlockMeta").invoke(v);
                        if (blk != null) {
                            String bname = String.valueOf(regGetName.invoke(blockReg, blk));
                            if (bname != null && !bname.isEmpty()) out.add(bname + ":" + meta);
                        }
                    }
                } catch (Throwable ignored) {}
            }
        } catch (Throwable ignored) {}

        // 4. GregTech RecipeMap.ALL_RECIPE_MAPS
        try {
            Class<?> rmCls = Class.forName("gregtech.api.recipe.RecipeMap");
            Map<?, ?> allMaps = (Map<?, ?>) rmCls.getField("ALL_RECIPE_MAPS").get(null);
            for (Object rm : allMaps.values()) {
                if (rm == null) continue;
                try {
                    java.util.Collection<?> recs = (java.util.Collection<?>) rm.getClass().getMethod("getAllRecipes").invoke(rm);
                    for (Object rec : recs) {
                        if (rec == null) continue;
                        Object[] outputs = (Object[]) rec.getClass().getField("mOutputs").get(rec);
                        if (outputs != null) {
                            for (Object st : outputs) {
                                addCraftableStack(out, st, blockReg, regGetName, mStackItem, mStackDamage, mBlockFromItem);
                            }
                        }
                    }
                } catch (Throwable ignored) {}
            }
        } catch (Throwable ignored) {}

        // 5. ThaumcraftApi crafting recipes (Arcane Workbench, Crucible, Infusion)
        try {
            Class<?> tcCls = Class.forName("thaumcraft.api.ThaumcraftApi");
            List<?> tcRecs = (List<?>) tcCls.getMethod("getCraftingRecipes").invoke(null);
            for (Object r : tcRecs) {
                if (r == null) continue;
                try {
                    Method mOut = r.getClass().getMethod("getRecipeOutput");
                    Object res = mOut.invoke(r);
                    if (stackCls.isInstance(res)) {
                        addCraftableStack(out, res, blockReg, regGetName, mStackItem, mStackDamage, mBlockFromItem);
                    }
                } catch (Throwable ignored) {}
            }
        } catch (Throwable ignored) {}

        // 6. BotaniaAPI (Mana Infusion, Rune Altar, Elven Trade, Pure Daisy)
        try {
            Class<?> botCls = Class.forName("vazkii.botania.api.BotaniaAPI");
            for (String fname : new String[]{"manaInfusionRecipes", "runeAltarRecipes", "elvenTradeRecipes"}) {
                try {
                    List<?> recs = (List<?>) botCls.getField(fname).get(null);
                    for (Object r : recs) {
                        if (r == null) continue;
                        Object res = r.getClass().getMethod("getOutput").invoke(r);
                        if (stackCls.isInstance(res)) {
                            addCraftableStack(out, res, blockReg, regGetName, mStackItem, mStackDamage, mBlockFromItem);
                        }
                    }
                } catch (Throwable ignored) {}
            }
            try {
                List<?> pdRecs = (List<?>) botCls.getField("pureDaisyRecipes").get(null);
                for (Object r : pdRecs) {
                    if (r == null) continue;
                    Object blk = r.getClass().getMethod("getOutput").invoke(r);
                    int meta = (Integer) r.getClass().getMethod("getOutputMeta").invoke(r);
                    if (blk != null) {
                        String bname = String.valueOf(regGetName.invoke(blockReg, blk));
                        if (bname != null && !bname.isEmpty()) out.add(bname + ":" + meta);
                    }
                }
            } catch (Throwable ignored) {}
        } catch (Throwable ignored) {}

        return out;
    }

    private static String inferShape(Object blk, String mcName, int renderType) {
        String lowName = mcName.toLowerCase();
        for (Class<?> c = blk.getClass(); c != null; c = c.getSuperclass()) {
            String n = c.getName();
            if (n.equals("net.minecraft.block.BlockAir")) return "air";
            if (n.equals("net.minecraft.block.BlockStairs")) return "stair";
            if (n.equals("net.minecraft.block.BlockSlab")) return "slab_bottom";
            if (n.equals("net.minecraft.block.BlockWall")) return "wall";
            if (n.equals("net.minecraft.block.BlockFence")) return "fence";
            if (n.equals("net.minecraft.block.BlockFenceGate")) return "fence";
            if (n.equals("net.minecraft.block.BlockPane")) {
                return lowName.contains("bars") ? "bars" : "pane";
            }
            if (n.equals("net.minecraft.block.BlockGlass") || n.equals("net.minecraft.block.BlockStainedGlass")
                    || n.equals("net.minecraft.block.BlockBreakable")) {
                return "glass";
            }
            if (n.equals("net.minecraft.block.BlockCarpet")) return "carpet";
            if (n.equals("net.minecraft.block.BlockTorch")) return "torch";
            if (n.equals("net.minecraft.block.BlockRotatedPillar")) return "pillar";
            if (n.equals("net.minecraft.block.BlockBush") || n.equals("net.minecraft.block.BlockFlower")
                    || n.equals("net.minecraft.block.BlockTallGrass")) {
                return "cross";
            }
            if (n.equals("net.minecraft.block.BlockTrapDoor")) return "trapdoor";
        }
        if (renderType == 1) return "cross";
        if (renderType == 2) return "torch";
        if (renderType == 10) return "stair";
        if (renderType == 11) return "fence";
        if (renderType == 18 || renderType == 41) return lowName.contains("bars") ? "bars" : "pane";
        if (renderType == 31) return "pillar";
        if (renderType == 32) return "wall";
        if (lowName.contains("glass") && !lowName.contains("pane")) return "glass";
        if (lowName.contains("pane")) return "pane";
        return "full";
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
