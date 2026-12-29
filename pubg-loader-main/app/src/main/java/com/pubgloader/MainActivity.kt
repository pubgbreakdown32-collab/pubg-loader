package com.pubgloader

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
            if (isInstalled(pkg)) "$k  ✓" else k
        }
        spinner.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_item, names)
        spinner.onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
            override fun onItemSelected(p: AdapterView<*>?, v: android.view.View?, pos: Int, id: Long) {
                refreshList()
            }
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

    private fun obbDir(pkg: String) =
        File(Environment.getExternalStorageDirectory(), "Android/obb/$pkg")

    private fun metaFile(pkg: String) = File(metaDir, "$pkg.json")

    private fun loadMeta(pkg: String): JSONObject {
        val f = metaFile(pkg)
        if (f.exists()) try { return JSONObject(f.readText()) } catch (_: Exception) {}
        return JSONObject().apply {
            put("added", JSONArray()); put("modified", JSONArray())
        }
    }

    private fun saveMeta(pkg: String, j: JSONObject) {
        metaFile(pkg).writeText(j.toString(2))
    }

    private fun grantPerm() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            if (!Environment.isExternalStorageManager()) {
                try {
                    startActivity(Intent(
                        Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                        Uri.parse("package:$packageName")))
                } catch (_: Exception) {
                    startActivity(Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION))
                }
            } else status.text = "✔ Storage permission OK"
        } else {
            status.text = "✔ Permission OK (Android <11)"
        }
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
        if (!obb.exists()) {
            status.text = "✖ OBB dir tidak ada. Install PUBG dulu."
            return
        }
        val fname = fileName(uri)
        val dest = File(obb, fname)
        val isCore = fname == "main.obb" || fname == "patch.obb"
        val msg = buildString {
            appendLine("File    : $fname")
            appendLine("Target  : ${dest.absolutePath}")
            if (dest.exists()) {
                appendLine()
                appendLine("⚠ File sudah ada — akan di-BACKUP dulu sebelum ditimpa")
            }
            if (isCore) {
                appendLine()
                appendLine("⚠ Ini file INTI PUBG (main.obb/patch.obb)")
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
            status.text = "✔ Ditambah: $fname → $pkg"
            refreshList()
        } catch (e: Exception) {
            status.text = "✖ ${e.message}"
        }
    }

    private fun confirmRestore() {
        val pkg = currentPkg()
        val meta = loadMeta(pkg)
        val added = meta.getJSONArray("added")
        val modified = meta.getJSONArray("modified")
        if (added.length() == 0 && modified.length() == 0) {
            status.text = "ℹ Tidak ada file yang dikelola."
            return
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
            if (bk.exists()) {
                bk.copyTo(File(obb, n), overwrite = true)
                bk.delete()
                rest++
            }
        }
        saveMeta(pkg, JSONObject().apply {
            put("added", JSONArray()); put("modified", JSONArray())
        })
        status.text = "✔ Dihapus: $del, Direstore: $rest"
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
            items.add("➕ Tambahan (${added.length()})")
            for (i in 0 until added.length()) items.add("   + ${added.getString(i)}")
        }
        if (modified.length() > 0) {
            items.add("✏ Ditimpa (${modified.length()})")
            for (i in 0 until modified.length()) items.add("   ~ ${modified.getString(i)}")
        }
        if (items.isEmpty()) items.add("(Belum ada file yang dikelola)")
        list.adapter = ArrayAdapter(
            this, android.R.layout.simple_list_item_1, items)
    }
}
