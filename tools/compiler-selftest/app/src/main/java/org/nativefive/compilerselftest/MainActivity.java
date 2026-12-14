package org.nativefive.compilerselftest;

import android.app.Activity;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class MainActivity extends Activity {
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private TextView output;
    private Button runButton;

    @Override
    public void onCreate(Bundle state) {
        super.onCreate(state);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(24, 24, 24, 24);

        TextView title = new TextView(this);
        title.setText("Teste experimental do Clang + LLD\nAndroid ARM64");
        title.setTextSize(22);
        root.addView(title);

        TextView warning = new TextView(this);
        warning.setText("Este teste compila apenas um arquivo C++ mínimo. Não contém arquivos nem código do jogo.");
        warning.setPadding(0, 16, 0, 16);
        root.addView(warning);

        runButton = new Button(this);
        runButton.setText("Executar teste do compilador");
        root.addView(runButton);

        output = new TextView(this);
        output.setTextIsSelectable(true);
        output.setTextSize(13);
        output.setPadding(0, 16, 0, 0);
        ScrollView scroll = new ScrollView(this);
        scroll.addView(output);
        root.addView(scroll, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1));

        setContentView(root);
        runButton.setOnClickListener(v -> startTest());
    }

    private void startTest() {
        runButton.setEnabled(false);
        output.setText("Iniciando...\n");
        executor.execute(() -> {
            String result;
            try {
                result = runCompilerTest();
            } catch (Exception e) {
                result = "FALHA: " + e.getClass().getSimpleName() + ": " + e.getMessage();
            }
            final String text = result;
            runOnUiThread(() -> {
                output.setText(text);
                runButton.setEnabled(true);
            });
        });
    }

    private String runCompilerTest() throws Exception {
        File clang = new File(getApplicationInfo().nativeLibraryDir, "libclang.so");
        File lld = new File(getApplicationInfo().nativeLibraryDir, "liblld.so");
        if (!clang.canExecute() || !lld.canExecute()) {
            return "FALHA: executáveis ausentes ou sem permissão em nativeLibraryDir.\n"
                    + "Clang: " + clang.getAbsolutePath() + " (" + clang.canExecute() + ")\n"
                    + "LLD: " + lld.getAbsolutePath() + " (" + lld.canExecute() + ")";
        }

        File work = new File(getFilesDir(), "compiler-selftest");
        if (!work.exists() && !work.mkdirs()) throw new Exception("Não foi possível criar diretório de teste");
        File source = new File(work, "hello.cpp");
        File object = new File(work, "hello.o");
        File shared = new File(work, "libhello.so");
        write(source, "extern \"C\" int nativefive_answer() { return 42; }\n");

        StringBuilder log = new StringBuilder();
        log.append("Clang: ").append(clang.getAbsolutePath()).append("\n");
        log.append("LLD: ").append(lld.getAbsolutePath()).append("\n\n");
        log.append(run(new String[]{clang.getAbsolutePath(), "--version"}, work));
        log.append("\nCompilando C++ para objeto ARM64...\n");
        log.append(run(new String[]{clang.getAbsolutePath(), "-target", "aarch64-linux-android26",
                "-c", "-fPIC", "-nostdinc", source.getAbsolutePath(), "-o", object.getAbsolutePath()}, work));
        if (!object.isFile() || object.length() == 0) throw new Exception("Clang não gerou objeto");
        log.append("\nLigando objeto com LLD...\n");
        log.append(run(new String[]{lld.getAbsolutePath(), "-flavor", "gnu", "-shared",
                object.getAbsolutePath(), "-o", shared.getAbsolutePath()}, work));
        if (!shared.isFile() || shared.length() == 0) throw new Exception("LLD não gerou biblioteca");
        log.append("\nSUCESSO: Clang compilou e LLD gerou libhello.so.\n");
        log.append("Objeto: ").append(object.length()).append(" bytes\n");
        log.append("Biblioteca: ").append(shared.length()).append(" bytes\n");
        log.append("Diretório: ").append(work.getAbsolutePath()).append("\n");
        return log.toString();
    }

    private String run(String[] command, File directory) throws Exception {
        Process process = new ProcessBuilder(command).directory(directory).redirectErrorStream(true).start();
        StringBuilder text = new StringBuilder();
        try (InputStream in = process.getInputStream()) {
            byte[] buffer = new byte[4096];
            int count;
            while ((count = in.read(buffer)) != -1) {
                text.append(new String(buffer, 0, count, StandardCharsets.UTF_8));
                if (text.length() > 20000) break;
            }
        }
        int exit = process.waitFor();
        text.append("\n[exit=").append(exit).append("]\n");
        if (exit != 0) throw new Exception("Comando falhou: " + String.join(" ", command) + "\n" + text);
        return text.toString();
    }

    private void write(File file, String value) throws Exception {
        try (FileOutputStream out = new FileOutputStream(file)) {
            out.write(value.getBytes(StandardCharsets.UTF_8));
        }
    }

    @Override
    protected void onDestroy() {
        executor.shutdownNow();
        super.onDestroy();
    }
}
