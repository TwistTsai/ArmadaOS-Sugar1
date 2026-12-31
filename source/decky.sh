for ui in webpack vite; do
    case "$ui" in
        webpack) tag=v3.3.1; hash=6320bcf990aacc1c7a8aff67e17c98ece66601d1a7cc3d21d4259c7273adb2bb ;;
        vite) tag=v4.0.0; hash=2c448e6610275d649f94e0e8c55b1b48b8f3cc49c591a7083e0a929d1ec2e5d6 ;;
    esac
    dir=/usr/share/decky-loader/$ui
    install -d -m0755 "$dir"
    curl --retry 5 --retry-all-errors -fsSL -o "$dir/PluginLoader" \
        "https://github.com/SteamDeckHomebrew/decky-loader/releases/download/$tag/PluginLoader-arm64"
    echo "$hash  $dir/PluginLoader" | sha256sum -c -
    chmod 0755 "$dir/PluginLoader"
    echo "$tag" > "$dir/.loader.version"
done
sed 's#${HOMEBREW_FOLDER}#/var/home/armada/homebrew#g' /ctx/build_files/plugin_loader-release.service > /etc/systemd/system/plugin_loader.service
