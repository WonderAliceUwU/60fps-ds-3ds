// Pre-script: adds the overlays listed in map.txt as Ghidra overlay memory blocks.
// map.txt (from tools/rom.py extract): "<file>.bin <RAM_ADDR_HEX> <size>" per line; arm9 is already loaded.
// @category DS60
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import java.io.*;
import java.nio.file.*;

public class AddOverlays extends GhidraScript {
    @Override
    public void run() throws Exception {
        String dir = getScriptArgs()[0];
        for (String line : Files.readAllLines(Paths.get(dir, "map.txt"))) {
            String[] p = line.trim().split("\\s+");
            if (p.length < 3 || p[0].equals("arm9.bin")) continue;
            byte[] data = Files.readAllBytes(Paths.get(dir, p[0]));
            Address start = toAddr(Long.parseLong(p[1], 16));
            String name = p[0].replace(".bin", "");
            var block = currentProgram.getMemory().createInitializedBlock(
                name, start, new ByteArrayInputStream(data), data.length, monitor, true);
            block.setRead(true); block.setWrite(true); block.setExecute(true);
            println("overlay " + name + " @ " + p[1]);
        }
    }
}
