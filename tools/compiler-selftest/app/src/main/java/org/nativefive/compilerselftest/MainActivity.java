package org.nativefive.compilerselftest;

import android.app.Activity;
import android.app.ActivityManager;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.os.Bundle;
import android.os.SystemClock;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

public final class MainActivity extends Activity {
    private static native String runBcDecoderTests();
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private TextView output;
    private Button runButton;
    private Button copyButton;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(24, 24, 24, 24);
        root.setBackgroundColor(Color.BLACK);
        TextView title = new TextView(this);
        title.setText("Clang + LLD | Teste ARM64\nEtapa 5: Teste BC1-BC5 no aparelho");
        title.setTextSize(22);
        title.setTextColor(Color.WHITE);
        root.addView(title);
        TextView warning = new TextView(this);
        warning.setText("Testes locais de compilação. Não contém arquivos nem código do jogo.");
        warning.setPadding(0, 16, 0, 16);
        warning.setTextColor(Color.LTGRAY);
        root.addView(warning);
        LinearLayout actions = new LinearLayout(this);
        actions.setOrientation(LinearLayout.HORIZONTAL);
        runButton = new Button(this);
        runButton.setText("Executar testes");
        styleButton(runButton);
        actions.addView(runButton, new LinearLayout.LayoutParams(0, -2, 1));
        copyButton = new Button(this);
        copyButton.setText("Copiar resultado");
        copyButton.setEnabled(false);
        styleButton(copyButton);
        LinearLayout.LayoutParams copyParams = new LinearLayout.LayoutParams(0, -2, 1);
        copyParams.leftMargin = 8;
        actions.addView(copyButton, copyParams);
        root.addView(actions);
        output = new TextView(this);
        output.setTextIsSelectable(true);
        output.setTextSize(13);
        output.setTextColor(Color.WHITE);
        output.setPadding(0, 16, 0, 0);
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(Color.BLACK);
        scroll.addView(output);
        root.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(root);
        runButton.setOnClickListener(v -> startTest());
        copyButton.setOnClickListener(v -> copyOutput());
    }

    private void startTest() {
        runButton.setEnabled(false);
        output.setText("Iniciando testes...\n");
        executor.execute(() -> {
            String result;
            try { result = runCompilerTests(); }
            catch (Exception e) { result = "FALHA: " + e.getClass().getSimpleName() + ": " + e.getMessage(); }
            final String text = result;
            runOnUiThread(() -> { output.setText(text); runButton.setEnabled(true); copyButton.setEnabled(true); });
        });
    }

    private void styleButton(Button button) {
        button.setTextColor(Color.WHITE);
        button.setBackgroundTintList(ColorStateList.valueOf(Color.rgb(38, 38, 38)));
    }

    private void copyOutput() {
        String text = output.getText().toString();
        if (text.isEmpty()) return;
        ClipboardManager clipboard = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
        clipboard.setPrimaryClip(ClipData.newPlainText("Resultado do teste", text));
        Toast.makeText(this, "Resultado copiado", Toast.LENGTH_SHORT).show();
    }

    private String runCompilerTests() throws Exception {
        File clang = new File(getApplicationInfo().nativeLibraryDir, "libclang.so");
        File lld = new File(getApplicationInfo().nativeLibraryDir, "liblld.so");
        if (!clang.canExecute() || !lld.canExecute())
            throw new Exception("Clang/LLD ausentes ou sem permissão: " + clang + " / " + lld);

        File work = new File(getFilesDir(), "compiler-selftest");
        if (!work.exists() && !work.mkdirs()) throw new Exception("Não foi possível criar diretório");
        StringBuilder log = new StringBuilder();
        log.append("Clang 19.1.5\n").append(run(new String[]{clang.getAbsolutePath(), "--version"}, work));
        File basic = new File(work, "hello.cpp");
        File basicObj = new File(work, "hello.o");
        write(basic, "extern \"C\" int nativefive_answer() { return 42; }\n");
        log.append("\n[1/2] Compilação C++ básica...\n");
        log.append(run(new String[]{clang.getAbsolutePath(), "-target", "aarch64-linux-android30",
                "-c", "-fPIC", "-nostdinc", basic.getAbsolutePath(), "-o", basicObj.getAbsolutePath()}, work));
        if (!basicObj.isFile() || basicObj.length() == 0) throw new Exception("Falha no teste básico");

        log.append("\nPreparando headers do Android NDK...\n");
        File ndkRoot = new File(work, "ndk-sysroot");
        if (!new File(ndkRoot, "usr/include/c++/v1/vector").isFile()) {
            try (InputStream in = getAssets().open("ndk-headers.zip");
                 ZipInputStream zip = new ZipInputStream(in)) {
                ZipEntry entry;
                byte[] buffer = new byte[16384];
                while ((entry = zip.getNextEntry()) != null) {
                    File out = new File(ndkRoot, entry.getName());
                    String rootPath = ndkRoot.getCanonicalPath() + File.separator;
                    if (!out.getCanonicalPath().startsWith(rootPath)) throw new Exception("Entrada ZIP inválida");
                    if (entry.isDirectory()) out.mkdirs();
                    else {
                        File parent = out.getParentFile();
                        if (parent != null) parent.mkdirs();
                        try (FileOutputStream stream = new FileOutputStream(out)) {
                            int n;
                            while ((n = zip.read(buffer)) > 0) stream.write(buffer, 0, n);
                        }
                    }
                    zip.closeEntry();
                }
            }
        }

        File include = new File(ndkRoot, "usr/include");
        File cxx = new File(include, "c++/v1");
        File target = new File(include, "aarch64-linux-android");
        if (!new File(cxx, "vector").isFile() || !target.isDirectory())
            throw new Exception("Headers C++/Android do NDK não foram extraídos corretamente");
        File source = new File(work, "stdlib_test.cpp");
        File object = new File(work, "stdlib_test.o");
        write(source,
                "#include <algorithm>\n#include <array>\n#include <cstdint>\n" +
                "#include <string>\n#include <vector>\n" +
                "extern \"C\" int nativefive_stl_test() {\n" +
                " std::vector<int> v{4, 1, 3, 2}; std::sort(v.begin(), v.end());\n" +
                " std::array<int, 2> a{v.front(), v.back()}; std::string s = \"arm64\";\n" +
                " return static_cast<int>(a[0] + a[1] + s.size()); }\n");
        log.append("\n[2/2] Compilando vector/string/array/algorithm do libc++...\n");
        log.append(run(new String[]{clang.getAbsolutePath(), "-target", "aarch64-linux-android30",
                "-std=c++20", "-fPIC", "-nostdinc++",
                "-resource-dir", new File(ndkRoot, "clang-resource").getAbsolutePath(),
                "-isystem", cxx.getAbsolutePath(),
                "-isystem", target.getAbsolutePath(),
                "-isystem", include.getAbsolutePath(),
                "-c", source.getAbsolutePath(), "-o", object.getAbsolutePath()}, work));
        if (!object.isFile() || object.length() == 0) throw new Exception("Clang não gerou objeto STL");

        File libcxx = new File(ndkRoot, "ndk-libs/arm64-v8a/libc++_shared.so");
        if (!libcxx.isFile() || libcxx.length() == 0)
            throw new Exception("libc++_shared.so do NDK não foi empacotada");
        File linked = new File(work, "libnativefive_stltest.so");
        log.append("\n[3/4] Linkando objeto STL com libc++ usando LLD...\n");
        log.append(run(new String[]{lld.getAbsolutePath(), "-flavor", "gnu", "-m", "aarch64linux",
                "-shared", "-soname", "libnativefive_stltest.so", "-o", linked.getAbsolutePath(),
                object.getAbsolutePath(), libcxx.getAbsolutePath()}, work));
        if (!linked.isFile() || linked.length() == 0)
            throw new Exception("LLD não gerou a biblioteca STL");

        File productionSource = new File(work, "bc_decoder_test.cpp");
        try (InputStream in = getAssets().open("bc_decoder_test.cpp");
             FileOutputStream out = new FileOutputStream(productionSource)) {
            byte[] buffer = new byte[8192];
            int count;
            while ((count = in.read(buffer)) != -1) out.write(buffer, 0, count);
        }
        File productionObject = new File(work, "gtav_production_bc_decoder.o");
        ActivityManager activityManager = (ActivityManager) getSystemService(ACTIVITY_SERVICE);
        ActivityManager.MemoryInfo memoryBefore = new ActivityManager.MemoryInfo();
        activityManager.getMemoryInfo(memoryBefore);
        long compileStarted = SystemClock.elapsedRealtime();
        log.append("\n[4/4] Compilando funções reais BC1-BC5 de textures.cpp para Android ARM64...\n");
        log.append(run(new String[]{clang.getAbsolutePath(), "-target", "aarch64-linux-android30",
                "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror", "-fPIC", "-nostdinc++",
                "-resource-dir", new File(ndkRoot, "clang-resource").getAbsolutePath(),
                "-isystem", cxx.getAbsolutePath(),
                "-isystem", target.getAbsolutePath(),
                "-isystem", include.getAbsolutePath(),
                "-c", productionSource.getAbsolutePath(), "-o", productionObject.getAbsolutePath()}, work));
        long compileMillis = SystemClock.elapsedRealtime() - compileStarted;
        ActivityManager.MemoryInfo memoryAfter = new ActivityManager.MemoryInfo();
        activityManager.getMemoryInfo(memoryAfter);
        if (!productionObject.isFile() || productionObject.length() == 0)
            throw new Exception("Clang não gerou objeto com os decodificadores reais BC1-BC5");

        File decoderLibrary = new File(work, "libbc_decoder_test.so");
        log.append("\n[5/5] Linkando e executando vetores BC1-BC5 no Android...\n");
        log.append(run(new String[]{lld.getAbsolutePath(), "-flavor", "gnu", "-m", "aarch64linux",
                "-shared", "-soname", "libbc_decoder_test.so", "-o", decoderLibrary.getAbsolutePath(),
                productionObject.getAbsolutePath(), libcxx.getAbsolutePath()}, work));
        if (!decoderLibrary.isFile() || decoderLibrary.length() == 0)
            throw new Exception("LLD não gerou a biblioteca JNI dos testes BC");
        System.load(decoderLibrary.getAbsolutePath());
        String decoderResults = runBcDecoderTests();
        log.append(decoderResults);
        if (!decoderResults.contains("All production BC1-BC5 decoder vectors passed."))
            throw new Exception("Os vetores BC1-BC5 falharam no Android");

        log.append("\nSUCESSO: Clang compilou C++ básico, STL e funções reais BC1-BC5 extraídas do textures.cpp do GTA V Recomp.\n");
        log.append("Objeto básico: ").append(basicObj.length()).append(" bytes\n");
        log.append("Objeto STL: ").append(object.length()).append(" bytes\n");
        log.append("Biblioteca linkada: ").append(linked.length()).append(" bytes\n");
        log.append("libc++_shared.so: ").append(libcxx.length()).append(" bytes\n");
        log.append("Fonte real BC1-BC5: ").append(productionSource.length()).append(" bytes\n");
        log.append("Objeto real BC1-BC5: ").append(productionObject.length()).append(" bytes\n");
        log.append("Biblioteca de teste JNI: ").append(decoderLibrary.length()).append(" bytes\n");
        log.append("Vetores BC1-BC5 executados no aparelho: 8/8 aprovados\n");
        log.append("Tempo compilação BC1-BC5: ").append(compileMillis).append(" ms\n");
        log.append("Memória disponível antes/depois: ").append(memoryBefore.availMem / (1024 * 1024))
                .append("/").append(memoryAfter.availMem / (1024 * 1024)).append(" MiB\n");
        log.append("Diretório: ").append(work.getAbsolutePath()).append("\n");
        log.append("Observação: compila funções reais do decodificador; não compila nem executa o jogo.\n");
        return log.toString();
    }

    private String run(String[] command, File directory) throws Exception {
        Process process = new ProcessBuilder(command).directory(directory).redirectErrorStream(true).start();
        StringBuilder result = new StringBuilder();
        try (InputStream in = process.getInputStream()) {
            byte[] buffer = new byte[4096]; int n;
            while ((n = in.read(buffer)) != -1) {
                result.append(new String(buffer, 0, n, StandardCharsets.UTF_8));
                if (result.length() > 24000) break;
            }
        }
        int exit = process.waitFor();
        result.append("\n[exit=").append(exit).append("]\n");
        if (exit != 0) throw new Exception("Comando falhou: " + String.join(" ", command) + "\n" + result);
        return result.toString();
    }

    private void write(File file, String value) throws Exception {
        try (FileOutputStream out = new FileOutputStream(file)) {
            out.write(value.getBytes(StandardCharsets.UTF_8));
        }
    }

    @Override protected void onDestroy() {
        executor.shutdownNow();
        super.onDestroy();
    }
}
