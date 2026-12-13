// @category DS60
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import java.nio.file.*;
public class MakeFuncs extends GhidraScript {
    public void run() throws Exception {
        int n = 0;
        for (String l : Files.readAllLines(Paths.get(getScriptArgs()[0]))) {
            Address a = toAddr(Long.parseLong(l.trim(), 16));
            disassemble(a);
            if (getFunctionAt(a) == null && createFunction(a, null) != null) n++;
        }
        println("created " + n);
    }
}
