// Post-script: exports the decompiled code so it can be searched with grep.
//   fn/<ADDRESS>.c   one function per file (prefixed with its overlay space if any)
//   functions.tsv    address, name, size, callers
//   refs.tsv         references into main RAM: from, to, type, referencing function
// @category DS60
import ghidra.app.decompiler.*;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import java.io.*;
import java.nio.file.*;
import java.util.*;

public class ExportDecomp extends GhidraScript {
    private String key(Address a) {
        String s = String.format("%08X", a.getOffset());
        return a.getAddressSpace().isOverlaySpace() ? a.getAddressSpace().getName() + "_" + s : s;
    }

    @Override
    public void run() throws Exception {
        Path out = Paths.get(getScriptArgs()[0]);
        Path fn = out.resolve("fn");
        Files.createDirectories(fn);
        DecompInterface d = new DecompInterface();
        d.openProgram(currentProgram);
        FunctionManager fm = currentProgram.getFunctionManager();
        try (PrintWriter idx = new PrintWriter(Files.newBufferedWriter(out.resolve("functions.tsv")))) {
            idx.println("address\tname\tsize\tcallers");
            int n = 0;
            for (Function f : fm.getFunctions(true)) {
                if (monitor.isCancelled()) break;
                List<String> callers = new ArrayList<>();
                for (Function c : f.getCallingFunctions(monitor)) callers.add(key(c.getEntryPoint()));
                idx.println(key(f.getEntryPoint()) + "\t" + f.getName() + "\t" + f.getBody().getNumAddresses()
                        + "\t" + String.join(",", callers));
                DecompileResults r = d.decompileFunction(f, 30, monitor);
                String c = r.decompileCompleted() ? r.getDecompiledFunction().getC() : "// decompilation failed\n";
                Files.writeString(fn.resolve(key(f.getEntryPoint()) + ".c"),
                        "// " + key(f.getEntryPoint()) + "  called from: " + String.join(", ", callers) + "\n" + c);
                n++;
            }
            println("functions exported: " + n);
        }
        ReferenceManager rm = currentProgram.getReferenceManager();
        try (PrintWriter refs = new PrintWriter(Files.newBufferedWriter(out.resolve("refs.tsv")))) {
            refs.println("from\tto\ttype\tfunction");
            AddressIterator it = rm.getReferenceSourceIterator(currentProgram.getMinAddress(), true);
            while (it.hasNext()) {
                Address from = it.next();
                for (Reference r : rm.getReferencesFrom(from)) {
                    long to = r.getToAddress().getOffset();
                    if (to < 0x02000000L || to >= 0x02400000L) continue;
                    Function f = fm.getFunctionContaining(from);
                    refs.println(key(from) + "\t" + key(r.getToAddress()) + "\t" + r.getReferenceType()
                            + "\t" + (f == null ? "" : key(f.getEntryPoint())));
                }
            }
        }
    }
}
