package org.nativefive.vulkandiagnostic;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.graphics.Color;
import android.os.Bundle;
import android.view.Gravity;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

public final class MainActivity extends Activity {
    private String report;
    private String bcReport = "BC decoder test has not been run yet.";
    private String textureReport = "Vulkan footprint upload/readback test has not been run yet.";
    private String samplingReport = "Vulkan shader texture sampling test has not been run yet.";
    private String bcUploadReport = "BC1–BC5 CPU decode to Vulkan GPU sampling test has not been run yet.";
    private String bcNativeFormatsReport = "BC4 R8_UNORM / BC5 R8G8_UNORM GPU sampling test has not been run yet.";
    private String plumeReport = "Plume Vulkan backend runtime test has not been run yet.";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        report = VulkanProbe.collectNative();

        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setPadding(24, 24, 24, 24);
        layout.setBackgroundColor(Color.BLACK);

        TextView heading = new TextView(this);
        heading.setText("Mali Vulkan | Etapa 12\nUpload de texturas com footprint");
        heading.setTextSize(22);
        heading.setTextColor(Color.WHITE);
        heading.setGravity(Gravity.CENTER_VERTICAL);
        layout.addView(heading, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        TextView warning = new TextView(this);
        warning.setText("Etapa 12: testa upload e readback Vulkan com offset, pitch de linha, mip 1 e camada 1 usando textura sintética. Não acessa arquivos do jogo.");
        warning.setTextColor(Color.LTGRAY);
        warning.setPadding(0, 12, 0, 16);
        layout.addView(warning);

        Button runBc = new Button(this);
        runBc.setText("Run BC1–BC5 ARM64 tests");
        TextView bcContent = new TextView(this);
        bcContent.setText(bcReport);
        bcContent.setTextSize(14);
        bcContent.setTextColor(Color.WHITE);
        runBc.setOnClickListener(view -> {
            bcReport = BcDecoderProbe.runNative();
            bcContent.setText(bcReport);
            runBc.setText(bcReport.contains("ALL 8 BC1-BC5 VECTORS PASSED")
                    ? "BC1–BC5 tests passed" : "BC1–BC5 test failed");
        });
        layout.addView(runBc, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        layout.addView(bcContent, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        Button runTexture = new Button(this);
        runTexture.setText("Run Vulkan footprint upload/readback test");
        TextView textureContent = new TextView(this);
        textureContent.setText(textureReport);
        textureContent.setTextSize(14);
        textureContent.setTextColor(Color.WHITE);
        runTexture.setOnClickListener(view -> {
            textureReport = VulkanTextureProbe.runNative();
            textureContent.setText(textureReport);
            runTexture.setText(textureReport.contains("VULKAN RGBA FOOTPRINT UPLOAD/READBACK PASSED")
                    ? "Vulkan footprint test passed" : "Vulkan footprint test finished");
        });
        layout.addView(runTexture, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        layout.addView(textureContent, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        Button runSampling = new Button(this);
        runSampling.setText("Run Vulkan shader texture sampling test");
        TextView samplingContent = new TextView(this);
        samplingContent.setText(samplingReport);
        samplingContent.setTextSize(14);
        samplingContent.setTextColor(Color.WHITE);
        runSampling.setOnClickListener(view -> {
            samplingReport = VulkanShaderSamplingProbe.runNative();
            samplingContent.setText(samplingReport);
            runSampling.setText(samplingReport.contains("VULKAN SHADER TEXTURE SAMPLING PASSED")
                    ? "Shader sampling test passed" : "Shader sampling test finished");
        });
        layout.addView(runSampling, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        layout.addView(samplingContent, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        Button runBcUpload = new Button(this);
        runBcUpload.setText("Run BC1–BC5 CPU decode → Vulkan GPU test");
        TextView bcUploadContent = new TextView(this);
        bcUploadContent.setText(bcUploadReport);
        bcUploadContent.setTextSize(14);
        bcUploadContent.setTextColor(Color.WHITE);
        runBcUpload.setOnClickListener(view -> {
            bcUploadReport = VulkanBcUploadProbe.runNative();
            bcUploadContent.setText(bcUploadReport);
            runBcUpload.setText(bcUploadReport.contains("BC1-BC5 CPU DECODE -> VULKAN GPU SAMPLING PASSED")
                    ? "BC1–BC5 GPU test passed" : "BC1–BC5 GPU test finished");
        });
        layout.addView(runBcUpload, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        layout.addView(bcUploadContent, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        Button runNativeFormats = new Button(this);
        runNativeFormats.setText("Run BC4 R8 / BC5 RG8 GPU sampling test");
        TextView nativeFormatsContent = new TextView(this);
        nativeFormatsContent.setText(bcNativeFormatsReport);
        nativeFormatsContent.setTextSize(14);
        nativeFormatsContent.setTextColor(Color.WHITE);
        runNativeFormats.setOnClickListener(view -> {
            bcNativeFormatsReport = VulkanBcNativeFormatsProbe.runNative();
            nativeFormatsContent.setText(bcNativeFormatsReport);
            runNativeFormats.setText(bcNativeFormatsReport.contains("BC4 R8_UNORM + BC5 R8G8_UNORM GPU SAMPLING PASSED")
                    ? "BC4 / BC5 native-format test passed" : "BC4 / BC5 native-format test finished");
        });
        layout.addView(runNativeFormats, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        layout.addView(nativeFormatsContent, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        Button runPlume = new Button(this);
        runPlume.setText("Run Plume Vulkan backend runtime test");
        TextView plumeContent = new TextView(this);
        plumeContent.setText(plumeReport);
        plumeContent.setTextSize(14);
        plumeContent.setTextColor(Color.WHITE);
        runPlume.setOnClickListener(view -> {
            plumeReport = PlumeVulkanProbe.runNative();
            plumeContent.setText(plumeReport);
            runPlume.setText(plumeReport.contains("PLUME VULKAN ANDROID BACKEND SMOKE TEST PASSED")
                    ? "Plume backend test passed" : "Plume backend test finished");
        });
        layout.addView(runPlume, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        layout.addView(plumeContent, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        Button copy = new Button(this);
        copy.setText("Copy diagnostic report");
        copy.setOnClickListener(view -> {
            ClipboardManager clipboard =
                    (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            String combined = report + "\n\nBC DECODER TEST\n" + bcReport
                    + "\n\nVULKAN TEXTURE TEST\n" + textureReport
                    + "\n\nVULKAN SHADER SAMPLING TEST\n" + samplingReport
                    + "\n\nBC CPU DECODE TO GPU TEST\n" + bcUploadReport
                    + "\n\nBC4/BC5 NATIVE FORMAT TEST\n" + bcNativeFormatsReport
                    + "\n\nPLUME VULKAN BACKEND TEST\n" + plumeReport;
            clipboard.setPrimaryClip(ClipData.newPlainText("Mali diagnostic", combined));
            copy.setText("Report copied");
        });
        layout.addView(copy, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        TextView content = new TextView(this);
        content.setText(report);
        content.setTextSize(13);
        content.setTextColor(Color.WHITE);
        content.setTextIsSelectable(true);
        content.setPadding(0, 16, 0, 16);

        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(Color.BLACK);
        scroll.addView(content);
        layout.addView(scroll, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1));

        setContentView(layout);
    }
}
