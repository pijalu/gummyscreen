import os
import subprocess
import shutil
from pathlib import Path
import platform
import json

Import("env")

# Load configuration
CONFIG_FILE = env.subst("$PROJECT_DIR/external_libs.json")

def load_config():
    """Load external libraries configuration"""
    if not os.path.exists(CONFIG_FILE):
        print(f"Warning: Configuration file {CONFIG_FILE} not found")
        return []
    
    with open(CONFIG_FILE, 'r') as f:
        config = json.load(f)
    
    return config.get("libraries", [])

def download_library(lib_config):
    """Download library from git repository"""
    name = lib_config["name"]
    repo = lib_config["repo"]
    version = lib_config.get("version", "master")
    lib_dir = env.subst(f"$PROJECT_DIR/lib/{name}")
    
    if os.path.exists(lib_dir):
        print(f"{name} already exists at {lib_dir}")
        return lib_dir
    
    print(f"Downloading {name} {version}...")
    os.makedirs(os.path.dirname(lib_dir), exist_ok=True)
    
    try:
        cmd = ["git", "clone", "--depth", "1"]
        if version != "master":
            cmd.extend(["--branch", version])
        cmd.extend([repo, lib_dir])
        
        subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True
        )
        print(f"Successfully downloaded {name} {version}")
        return lib_dir
        
    except subprocess.CalledProcessError as e:
        print(f"Error downloading {name}: {e}")
        print(f"stderr: {e.stderr}")
        raise

def build_cmake_library(lib_config, lib_dir):
    """Build library using CMake"""
    name = lib_config["name"]
    build_dir = os.path.join(lib_dir, "build")
    lock_file = os.path.join(lib_dir, ".built")
    
    # Check if already built
    if os.path.exists(lock_file):
        print(f"{name} already built, skipping...")
        return build_dir
    
    print(f"Building {name}...")
    
    try:
        os.makedirs(build_dir, exist_ok=True)
        
        # Configure with CMake
        cmake_args = ["cmake", ".."]
        
        # Add custom CMake options from config
        cmake_options = lib_config.get("cmake_options", {})
        for key, value in cmake_options.items():
            if isinstance(value, bool):
                cmake_args.append(f"-D{key}={'ON' if value else 'OFF'}")
            else:
                cmake_args.append(f"-D{key}={value}")
        
        print(f"Running CMake configure for {name}...")
        result = subprocess.run(
            cmake_args,
            cwd=build_dir,
            check=True,
            capture_output=True,
            text=True
        )
        
        # Build
        build_config = lib_config.get("build_config", "Release")
        print(f"Compiling {name}...")
        subprocess.run(
            ["cmake", "--build", ".", "--config", build_config],
            cwd=build_dir,
            check=True,
            capture_output=True,
            text=True
        )
        
        print(f"Successfully built {name}")
        
        # Create .pioignore to prevent PlatformIO from compiling source files
        pioignore_path = os.path.join(lib_dir, ".pioignore")
        with open(pioignore_path, 'w') as f:
            f.write("# Ignore all source files - we use the pre-built library\n")
            f.write("*\n")
        print(f"Created .pioignore for {name}")
        
        Path(lock_file).touch()
        return build_dir
        
    except subprocess.CalledProcessError as e:
        print(f"Error building {name}: {e}")
        print(f"stdout: {e.stdout}")
        print(f"stderr: {e.stderr}")
        raise

def configure_library_env(lib_config, lib_dir, build_dir):
    """Configure build environment with library paths"""
    name = lib_config["name"]
    
    # CRITICAL: Prevent PlatformIO from building the library sources
    # Add to lib_ignore to exclude from automatic compilation
    env.Append(LIB_IGNORE=[name])
    
    # Add include paths
    include_paths = lib_config.get("include_paths", [])
    for inc_path in include_paths:
        full_path = os.path.join(lib_dir, inc_path)
        if os.path.exists(full_path):
            env.Append(CPPPATH=[full_path])
            print(f"Added include path: {full_path}")
    
    # Add build directory for generated files (config headers, etc.)
    if build_dir and os.path.exists(build_dir):
        env.Append(CPPPATH=[build_dir])
        print(f"Added build include path: {build_dir}")
        
        # Also check for common subdirectories with generated headers
        for subdir in ["include", ".", "lib"]:
            gen_include = os.path.join(build_dir, subdir)
            if os.path.exists(gen_include) and gen_include != build_dir:
                env.Append(CPPPATH=[gen_include])
                print(f"Added generated include path: {gen_include}")
    
    # Find and add static library
    lib_paths = lib_config.get("lib_paths", [])
    lib_names = lib_config.get("lib_names", [])
    
    found_libs = []
    for lib_path in lib_paths:
        for lib_name in lib_names:
            # Try different extensions and naming conventions
            possible_names = [
                f"lib{lib_name}.a",
                f"{lib_name}.a",
                f"lib{lib_name}_static.a",
                f"{lib_name}_static.a",
            ]
            
            for possible_name in possible_names:
                full_path = os.path.join(lib_dir, lib_path, possible_name)
                if os.path.exists(full_path):
                    print(f"Found {name} library at: {full_path}")
                    env.Append(LIBS=[File(full_path)])
                    found_libs.append(full_path)
                    break
    
    if not found_libs and lib_names:
        # Fallback: add library path and names
        print(f"Warning: Could not find {name} static libraries, using fallback")
        for lib_path in lib_paths:
            env.Append(LIBPATH=[os.path.join(lib_dir, lib_path)])
        for lib_name in lib_names:
            env.Append(LIBS=[lib_name])
    
    # Add system libraries
    system_libs = lib_config.get("system_libs", [])
    for sys_lib in system_libs:
        # Platform-specific system libraries
        if isinstance(sys_lib, dict):
            current_platform = platform.system()
            if current_platform in sys_lib:
                env.Append(LIBS=[sys_lib[current_platform]])
        else:
            env.Append(LIBS=[sys_lib])
    
    # Add defines
    defines = lib_config.get("defines", [])
    for define in defines:
        env.Append(CPPDEFINES=[define])
    
    print(f"{name} configuration complete")

def process_library(lib_config):
    """Process a single library: download, build, and configure"""
    name = lib_config["name"]
    build_system = lib_config.get("build_system", "cmake")
    
    print(f"\n{'='*60}")
    print(f"Processing library: {name}")
    print(f"{'='*60}")
    
    # Download
    lib_dir = download_library(lib_config)
    
    # Build
    build_dir = None
    if build_system == "cmake":
        build_dir = build_cmake_library(lib_config, lib_dir)
    elif build_system == "none":
        print(f"{name} does not require building")
    else:
        print(f"Warning: Unknown build system '{build_system}' for {name}")
    
    # Configure environment
    configure_library_env(lib_config, lib_dir, build_dir)

def main():
    """Main entry point"""
    libraries = load_config()
    
    if not libraries:
        print("No external libraries configured")
        return
    
    print(f"\nProcessing {len(libraries)} external libraries...")
    
    for lib_config in libraries:
        try:
            process_library(lib_config)
        except Exception as e:
            print(f"Error processing library {lib_config.get('name', 'unknown')}: {e}")
            # Continue with other libraries or raise depending on your needs
            # raise

# Run the script
main()