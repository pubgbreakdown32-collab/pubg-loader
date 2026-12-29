#!/usr/bin/env python3
"""
Generator project PubgLoader — membuat semua file siap build APK.
Jalankan: python build_project.py <path-ke-repo>
Contoh  : python build_project.py pubg-loader
"""
import os, sys, pathlib

FILES = {
"settings.gradle": """pluginManagement {
    repositories { google(); mavenCentral(); gradlePluginPortal() }
}
dependencyResolutionManagement {
    repositories { google(); mavenCentral() }
}
rootProject.name = "PubgLoader"
include ':app'
""",
"build.gradle": """plugins {
    id 'com.android.application' version '8.2.0' apply false
    id 'org.jetbrains.kotlin.android' version '1.9.20' apply false
}
""",
"gradle.properties": """android.useAndroidX=true
kotlin.code.style=official
org.gradle.jvmargs=-Xmx2048m
android.nonTransitiveRClass=true
""",
".gitignore": """.gradle/
build/
app/build/
local.properties
*.iml
.idea/
""",
"app/build.gradle": """plugins {
    id 'com.android.application'
    id 'org.jetbrains.kotlin.android'
}
android {
    namespace 'com.pubgloader'
    compileSdk 34
    defaultConfig {
        applicationId "com.pubgloader"
        minSdk 26
        targetSdk 34
        versionCode 2
        versionName "1.1"
    }
    buildTypes { debug { minifyEnabled false } }
    compileOptions {
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = '17' }
}
dependencies {
    implementation 'androidx.appcompat:appcompat:1.6.1'
    implementation 'androidx.core:core-ktx:1.12.0'
}
""",
"app/src/main/AndroidManifest.xml": """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-permission android:name="android.permission.MANAGE_EXTERNAL_STORAGE"/>
    <uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE"/>
    <uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE"
        android:maxSdkVersion="32"/>
    <application
        android:allowBackup="false"
        android:label="@string/app_name"
        android:theme="@style/Theme.App">
        <activity android:name=".MainActivity" android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN"/>
                <category android:name="android.intent.category.LAUNCHER"/>
            </intent-filter>
        </activity>
    </application>
</manifest>
""",
"app/src/main/res/values/strings.xml": """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">PUBG Loader</string>
</resources>
""",
"app/src/main/res/values/themes.xml": """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="Theme.App" parent="Theme.AppCompat.NoActionBar"/>
</resources>
""",
"app/src/main/res/layout/activity_main.xml": """<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:orientation="vertical"
    android:padding="16dp"
    android:background="#0D1B2A"
    android:layout_width="match_parent"
    android:layout_height="match_parent">

    <TextView
        android:text="PUBG File Loader v1.1"
        android:textSize="22sp"
        android:textColor="#FFD60A"
        android:textStyle="bold"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"/>

    <TextView
        android:text="Pilih varian PUBG:"
        android:textColor="#FFF"
        android:layout_marginTop="12dp"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"/>

    <Spinner
        android:id="@+id/spinner"
        android:background="#1B263B"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"/>

    <LinearLayout
        android:orientation="horizontal"
        android:layout_marginTop="12dp"
        android:layout_width="match_parent"
        android:layout_height="wrap_content">
        <Button android:id="@+id/btnPerm"
            android:text="Grant Storage"
            android:layout_weight="1"
            android:layout_width="0dp"
            android:layout_height="wrap_content"/>
        <Button android:id="@+id/btnRefresh"
            android:text="Refresh"
            android:layout_weight="1"
            android:layout_width="0dp"
            android:layout_height="wrap_content"/>
    </LinearLayout>

    <LinearLayout
        android:orientation="horizontal"
        android:layout_marginTop="8dp"
        android:layout_width="match_parent"
        android:layout_height="wrap_content">
        <Button android:id="@+id/btnAdd"
            android:text="Add File"
            android:layout_weight="1"
            android:layout_width="0dp"
            android:layout_height="wrap_content"/>
        <Button android:id="@+id/btnRestore"
            android:text="Remove &amp; Restore"
            android:layout_weight="1"
            android:layout_width="0dp"
            android:layout_height="wrap_content"/>
    </LinearLayout>

    <TextView
        android:id="@+id/status"
        android:text="Ready"
        android:textColor="#52B788"
        android:textStyle="bold"
        android:layout_marginTop="12dp"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"/>

    <ListView
        android:id="@+id/list"
        android:layout_marginTop="8dp"
        android:background="#1B263B"
        android:layout_width="match_parent"
        android:layout_height="0dp"
        android:layout_weight="1"/>
</LinearLayout>
""",
"app/src/main/java/com/pubgloader/MainActivity.kt": r"""package com.pubgloader

import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.provider.OpenableColumns
import android.provider.Settings
import android.widget.*
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream

class MainActivity : AppCompatActivity() {
    private val variants = linkedMapOf(
        "PUBG Global" to "com.tencent.ig",
        "PUBG Korea"  to "com.pubg.krmobile",
        "PUBG TW/HK"  to "com.rekoo.pubgm",
        "PUBG Lite"   to "com.tencent.iglite",
        "BGMI"        to "com.pubg.imobile",
        "PUBG VN"     to "com.vng.pubgmobile"
    )
    private lateinit var spinner: Spinner
    private lateinit var status: TextView
    private lateinit var list: ListView
    private lateinit var metaDir: File
    private lateinit var backupDir: File

    override fun onCreate(s: Bundle?) {
        super.onCreate(s)
        metaDir = File(filesDir, "meta").apply { mkdirs() }
        backupDir = File(filesDir, "backup").apply { mkdirs() }
        setContentView(R.layout.activity_main)
        spinner = findViewById(R.id.spinner)
        status  = findViewById(R.id.status)
        list    = findViewById(R.id.list)
        val names = variants.map { (k, pkg) ->
            if (isInstalled(pkg)) "$k  \u2713" else k
        }
        spinner.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_item, names)
        spinner.onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
            override fun onItemSelected(p: AdapterView<*>?, v: android.view.View?, pos: Int, id: Long) { refreshList() }
            override fun onNothingSelected(p: AdapterView<*>?) {}
        }
        findViewById<Button>(R.id.btnPerm).setOnClickListener { grantPerm() }
        findViewById<Button>(R.id.btnAdd).setOnClickListener { pickFiles() }
        findViewById<Button>(R.id.btnRestore).setOnClickListener { confirmRestore() }
        findViewById<Button>(R.id.btnRefresh).setOnClickListener { refreshList() }
        refreshList()
    }

    private fun currentPkg(): String = variants.values.toList()[spinner.selectedItemPosition]
    private fun isInstalled(pkg: String): Boolean = try {
        packageManager.getPackageInfo(pkg, 0); true
    } catch (_: Exception) { false }
    private fun obbDir(pkg: String) = File(Environment.getExternalStorageDirectory(), "Android/obb/$pkg")
    private fun metaFile(pkg: String) = File(metaDir, "$pkg.json")

    private fun loadMeta(pkg: String): JSONObject {
        val f = metaFile(pkg)
        if (f.exists()) try { return JSONObject(f.readText()) } catch (_: Exception) {}
        return JSONObject().apply { put("added", JSONArray()); put("modified", JSONArray()) }
    }
    private fun saveMeta(pkg: String, j: JSONObject) { metaFile(pkg).writeText(j.toString(2)) }

    private fun grantPerm() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            if (!Environment.isExternalStorageManager()) {
                try {
                    startActivity(Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                        Uri.parse("package:$packageName")))
                } catch (_: Exception) {
                    startActivity(Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION))
                }
            } else status.text = "\u2714 Storage permission OK"
        } else status.text = "\u2714 Permission OK (Android <11)"
    }

    private fun pickFiles() {
        val i = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "*/*"
            putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
        }
        @Suppress("DEPRECATION")
        startActivityForResult(i, 1001)
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(req: Int, res: Int, data: Intent?) {
        super.onActivityResult(req, res, data)
        if (req != 1001 || res != RESULT_OK || data == null) return
        val uris = mutableListOf<Uri>()
        data.data?.let { uris.add(it) }
        data.clipData?.let { for (i in 0 until it.itemCount) uris.add(it.getItemAt(i).uri) }
        uris.forEach { handleFile(it) }
    }

    private fun fileName(uri: Uri): String {
        var n = "unknown.pak"
        contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use {
            if (it.moveToFirst()) n = it.getString(0)
        }
        return n
    }

    private fun handleFile(uri: Uri) {
        val pkg = currentPkg()
        val obb = obbDir(pkg)
        if (!obb.exists()) { status.text = "\u2716 OBB dir tidak ada. Install PUBG dulu."; return }
        val fname = fileName(uri)
        val dest = File(obb, fname)
        val isCore = fname == "main.obb" || fname == "patch.obb"
        val msg = buildString {
            appendLine("File    : $fname")
            appendLine("Target  : ${dest.absolutePath}")
            if (dest.exists()) {
                appendLine(); appendLine("\u26A0 File sudah ada \u2014 akan di-BACKUP dulu sebelum ditimpa")
            }
            if (isCore) {
                appendLine(); appendLine("\u26A0 Ini file INTI PUBG (main.obb/patch.obb)")
                appendLine("Risiko deteksi lebih tinggi. Backup tersedia.")
            }
        }
        AlertDialog.Builder(this)
            .setTitle("Konfirmasi Tambah File")
            .setMessage(msg)
            .setPositiveButton("Lanjut") { _, _ -> doAdd(uri, pkg, fname) }
            .setNegativeButton("Batal", null)
            .show()
    }

    private fun doAdd(uri: Uri, pkg: String, fname: String) {
        try {
            val obb = obbDir(pkg)
            val dest = File(obb, fname)
            val meta = loadMeta(pkg)
            val added = meta.getJSONArray("added")
            val modified = meta.getJSONArray("modified")
            if (dest.exists()) {
                val bk = File(backupDir, "${pkg}__${fname}")
                if (!bk.exists()) {
                    dest.copyTo(bk, overwrite = true)
                    var listed = false
                    for (i in 0 until modified.length())
                        if (modified.getString(i) == fname) { listed = true; break }
                    if (!listed) modified.put(fname)
                }
            }
            contentResolver.openInputStream(uri)?.use { inp ->
                FileOutputStream(dest).use { out -> inp.copyTo(out) }
            }
            var listedAdd = false
            for (i in 0 until added.length())
                if (added.getString(i) == fname) { listedAdd = true; break }
            if (!listedAdd) added.put(fname)
            meta.put("added", added)
            meta.put("modified", modified)
            saveMeta(pkg, meta)
            status.text = "\u2714 Ditambah: $fname \u2192 $pkg"
            refreshList()
        } catch (e: Exception) { status.text = "\u2716 ${e.message}" }
    }

    private fun confirmRestore() {
        val pkg = currentPkg()
        val meta = loadMeta(pkg)
        val added = meta.getJSONArray("added")
        val modified = meta.getJSONArray("modified")
        if (added.length() == 0 && modified.length() == 0) {
            status.text = "\u2139 Tidak ada file yang dikelola."; return
        }
        AlertDialog.Builder(this)
            .setTitle("Konfirmasi Hapus & Restore")
            .setMessage("Akan menghapus ${added.length()} file tambahan & restore ${modified.length()} file asli. Lanjut?")
            .setPositiveButton("Ya") { _, _ -> doRestore(pkg, added, modified) }
            .setNegativeButton("Batal", null)
            .show()
    }

    private fun doRestore(pkg: String, added: JSONArray, modified: JSONArray) {
        val obb = obbDir(pkg)
        var del = 0; var rest = 0
        for (i in 0 until added.length()) {
            val f = File(obb, added.getString(i))
            if (f.exists() && f.delete()) del++
        }
        for (i in 0 until modified.length()) {
            val n = modified.getString(i)
            val bk = File(backupDir, "${pkg}__${n}")
            if (bk.exists()) { bk.copyTo(File(obb, n), overwrite = true); bk.delete(); rest++ }
        }
        saveMeta(pkg, JSONObject().apply { put("added", JSONArray()); put("modified", JSONArray()) })
        status.text = "\u2714 Dihapus: $del, Direstore: $rest"
        refreshList()
    }

    private fun refreshList() {
        if (!::list.isInitialized) return
        val pkg = currentPkg()
        val meta = loadMeta(pkg)
        val items = mutableListOf<String>()
        val added = meta.getJSONArray("added")
        val modified = meta.getJSONArray("modified")
        if (added.length() > 0) {
            items.add("\u2795 Tambahan (${added.length()})")
            for (i in 0 until added.length()) items.add("   + ${added.getString(i)}")
        }
        if (modified.length() > 0) {
            items.add("\u270F Ditimpa (${modified.length()})")
            for (i in 0 until modified.length()) items.add("   ~ ${modified.getString(i)}")
        }
        if (items.isEmpty()) items.add("(Belum ada file yang dikelola)")
        list.adapter = ArrayAdapter(this, android.R.layout.simple_list_item_1, items)
    }
}
""",
".github/workflows/build.yml": """name: Build APK

on:
  push:
    branches: [ main, master ]
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-java@v4
        with:
          distribution: 'temurin'
          java-version: '17'

      - uses: gradle/actions/setup-gradle@v3
        with:
          gradle-version: '8.4'

      - name: Build Debug APK
        run: gradle assembleDebug --no-daemon

      - name: Show APK size
        run: ls -lh app/build/outputs/apk/debug/

      - name: Upload APK
        uses: actions/upload-artifact@v4
        with:
          name: pubg-loader-apk
          path: app/build/outputs/apk/debug/app-debug.apk
          retention-days: 30
""",
}

def write_file(base, rel, content):
    p = pathlib.Path(base) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    print(f"  \u2714 {rel}")

def main():
    if len(sys.argv) < 2:
        print("Usage: python build_project.py <path-to-cloned-repo>")
        print("Contoh: python build_project.py pubg-loader")
        sys.exit(1)
    base = sys.argv[1]
    print(f"[*] Menulis {len(FILES)} file ke: {base}")
    for rel, content in FILES.items():
        write_file(base, rel, content)
    print("\n[OK] Semua file siap.")
    print("\nLangkah berikutnya:")
    print(f"  cd {base}")
    print("  git add .")
    print('  git commit -m "Add PUBG Loader project"')
    print("  git push")
    print("\nLalu buka https://github.com/pubgbreakdown32-collab/pubg-loader/actions")

if __name__ == "__main__":
    main()
