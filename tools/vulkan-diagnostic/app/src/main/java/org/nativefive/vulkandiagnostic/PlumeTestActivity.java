package org.nativefive.vulkandiagnostic;

import android.app.Activity;
import android.graphics.Color;
import android.os.Bundle;
import android.widget.LinearLayout;
import android.widget.TextView;

public final class PlumeTestActivity extends Activity {
    @Override protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setPadding(24, 24, 24, 24);
        layout.setBackgroundColor(Color.BLACK);
        TextView heading = new TextView(this);
        heading.setText("Plume Vulkan — isolated runtime test");
        heading.setTextColor(Color.WHITE);
        heading.setTextSize(20);
        layout.addView(heading);
        TextView result = new TextView(this);
        result.setTextColor(Color.WHITE);
        result.setTextIsSelectable(true);
        result.setText("Running Plume backend test...");
        layout.addView(result);
        setContentView(layout);
        result.post(() -> {
            try { result.setText(PlumeVulkanProbe.runNative()); }
            catch (Throwable error) { result.setText("JAVA-LEVEL FAILURE:\n" + error.getClass().getName() + ": " + error.getMessage()); }
        });
    }
}
