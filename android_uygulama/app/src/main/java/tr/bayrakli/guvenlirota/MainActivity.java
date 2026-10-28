package tr.bayrakli.guvenlirota;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.util.Log;
import android.webkit.ConsoleMessage;
import android.webkit.GeolocationPermissions;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.view.View;
import android.view.WindowInsets;
import android.widget.FrameLayout;

import androidx.webkit.WebViewAssetLoader;

/**
 * Guvenli Rota Bayrakli - Android kabugu.
 *
 * Asil uygulama (harita, rota hesabi, veriler) uygulama_verisi\app klasorundeki web uygulamasidir.
 * Bu sinif onu APK'nin icinden (assets) bir WebView ile acar:
 *  - WebViewAssetLoader dosyalari https://appassets.androidplatform.net/assets/... adresinden sunar;
 *    "https" oldugu icin tarayici GPS'e izin verir ve fetch() ile JSON okumak calisir.
 *  - Rota hesabi tamamen telefonda yapilir, internet sadece harita altligi icin gerekir.
 */
public class MainActivity extends Activity {

    private static final String ADRES = "https://appassets.androidplatform.net/assets/app/index.html";
    private static final int KONUM_IZNI = 1;

    private WebView web;
    private String bekleyenKaynak;                         // izin sonucu gelene kadar bekleyen GPS istegi
    private GeolocationPermissions.Callback bekleyenCevap;

    @Override
    protected void onCreate(Bundle kayit) {
        super.onCreate(kayit);

        // Android 15+ uygulamayi ekranin tamamina yayar; durum cubugu ile alt cubugun altinda bosluk birak
        FrameLayout kok = new FrameLayout(this);
        kok.setBackgroundColor(Color.parseColor("#14532d"));
        if (Build.VERSION.SDK_INT >= 35) {
            kok.setOnApplyWindowInsetsListener((v, ic) -> {
                Insets i = ic.getInsets(WindowInsets.Type.systemBars());
                v.setPadding(i.left, i.top, i.right, i.bottom);
                return ic;
            });
        }
        web = new WebView(this);
        // Bazi bilgisayarlarda emulatorun ekran karti web icerigini cizemiyor (siyah ekran).
        // Emulatorde yazilimla ciz; gercek telefonda donanim cizimi kalir.
        if (Build.PRODUCT.contains("sdk") || Build.FINGERPRINT.contains("generic"))
            web.setLayerType(View.LAYER_TYPE_SOFTWARE, null);
        kok.addView(web);
        setContentView(kok);

        WebViewAssetLoader yukleyici = new WebViewAssetLoader.Builder()
                .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();

        WebSettings ayar = web.getSettings();
        ayar.setJavaScriptEnabled(true);
        ayar.setDomStorageEnabled(true);
        ayar.setGeolocationEnabled(true);
        ayar.setAllowFileAccess(false);

        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest istek) {
                return yukleyici.shouldInterceptRequest(istek.getUrl());   // APK icindeki dosya; degilse null -> internet
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest istek) {
                Uri u = istek.getUrl();
                if ("appassets.androidplatform.net".equals(u.getHost())) return false;
                startActivity(new Intent(Intent.ACTION_VIEW, u));            // OSM atif baglantisi vb. tarayicida acilsin
                return true;
            }
        });

        // hata ayiklama surumunde: Chrome'da chrome://inspect ile sayfa incelenebilir
        if ((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0) WebView.setWebContentsDebuggingEnabled(true);

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onConsoleMessage(ConsoleMessage m) {        // JavaScript hatalari Logcat'te gorunsun
                Log.i("GuvenliRota", m.message() + " (" + m.sourceId() + ":" + m.lineNumber() + ")");
                return true;
            }

            @Override
            public void onGeolocationPermissionsShowPrompt(String kaynak, GeolocationPermissions.Callback cevap) {
                if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED) {
                    cevap.invoke(kaynak, true, false);
                } else {
                    bekleyenKaynak = kaynak;
                    bekleyenCevap = cevap;
                    requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION,
                            Manifest.permission.ACCESS_COARSE_LOCATION}, KONUM_IZNI);
                }
            }
        });

        if (kayit == null) web.loadUrl(ADRES);
        else web.restoreState(kayit);
    }

    @Override
    public void onRequestPermissionsResult(int kod, String[] izinler, int[] sonuclar) {
        if (kod != KONUM_IZNI || bekleyenCevap == null) return;
        boolean verildi = false;
        for (int s : sonuclar) verildi |= s == PackageManager.PERMISSION_GRANTED;
        bekleyenCevap.invoke(bekleyenKaynak, verildi, false);
        bekleyenCevap = null;
    }

    @Override
    protected void onSaveInstanceState(Bundle kayit) {
        super.onSaveInstanceState(kayit);
        web.saveState(kayit);
    }

    @Override
    protected void onDestroy() {
        web.destroy();
        super.onDestroy();
    }
}
