import gzip
import os
import subprocess
import sys

PYTHON = sys.executable


def is_no_psram_build():
    try:
        Import("env")  # noqa: F821 - available when PlatformIO executes this as a pre-script
        return env["PIOENV"] == "esp32-s3-no-psram"  # noqa: F821
    except Exception:
        return False


def run_inline_script(no_psram):
    # Run inline scripts first; each script has a standalone-friendly fallback argument.
    feature_args = ["--no-psram"] if no_psram else []
    subprocess.run([PYTHON, "scripts/inline_web.py", *feature_args], check=True)
    subprocess.run([PYTHON, "scripts/inline_update.py", *feature_args], check=True)

def embed_files(no_psram):
    data_dir = "data/www"
    suffix = "_no_psram" if no_psram else ""
    out_file = f"include/network/web_assets{suffix}.h"
    
    if not os.path.exists(data_dir):
        print(f"Directory {data_dir} not found. Skipping web embed.")
        return

    # Ensure output directory exists
    os.makedirs(os.path.dirname(out_file), exist_ok=True)

    import hashlib
    
    # We only want to embed these specific files
    target_files = [
        f"index_inlined{suffix}.html",
        f"update_inlined{suffix}.html",
        f"login_inlined{suffix}.html"
    ]
    
    files = [os.path.join(data_dir, f) for f in target_files if os.path.exists(os.path.join(data_dir, f))]
    files.sort()
    
    hasher = hashlib.md5()
    for filepath in files:
        with open(filepath, "rb") as bf:
            content = bf.read()
            content = content.replace(b'\r', b'')
            hasher.update(content)
            
    current_hash = hasher.hexdigest()
    hash_file = f"include/network/.web_assets{suffix}.hash"
    
    if os.path.exists(hash_file) and os.path.exists(out_file):
        with open(hash_file, "r") as hf:
            if hf.read().strip() == current_hash:
                print("Web assets unchanged. Skipping generation.")
                return

    with open(out_file, "w") as f:
        guard = "WEB_ASSETS_NO_PSRAM_H" if no_psram else "WEB_ASSETS_H"
        f.write(f"#ifndef {guard}\n")
        f.write(f"#define {guard}\n\n")
        f.write("#include <Arduino.h>\n\n")
        
        for filepath in files:
            with open(filepath, "rb") as bf:
                content = bf.read()
                content = content.replace(b'\r', b'')
                
            compressed = bytearray(gzip.compress(content, mtime=0))
            if len(compressed) >= 10:
                compressed[9] = 255
            
            rel_path = os.path.relpath(filepath, data_dir).replace("\\", "/")
            var_name = "web_asset_" + rel_path.replace("/", "_").replace(".", "_").replace("-", "_")
            
            f.write(f"const uint8_t {var_name}[] PROGMEM = {{\n")
            for i in range(0, len(compressed), 16):
                chunk = compressed[i:i+16]
                f.write("    " + ", ".join(f"0x{b:02x}" for b in chunk) + ",\n")
            f.write("};\n")
            f.write(f"const size_t {var_name}_len = {len(compressed)};\n\n")

        f.write(f"#endif // {guard}\n")
        
    with open(hash_file, "w") as hf:
        hf.write(current_hash)

if __name__ == "__main__":
    no_psram = is_no_psram_build() or "--no-psram" in sys.argv[1:]
    run_inline_script(no_psram)
    embed_files(no_psram)
