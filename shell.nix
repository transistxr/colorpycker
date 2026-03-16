{ pkgs ? import <nixpkgs> {} }:

pkgs.mkShell {
  buildInputs = with pkgs; [
    # GStreamer plugins
    gst_all_1.gstreamer
    gst_all_1.gst-plugins-base
    gst_all_1.gst-plugins-good
    pipewire
  ];

  nativeBuildInputs = with pkgs; [
    gobject-introspection
  ];

  packages = with pkgs; [
    # Python with all deps from nixpkgs
    (python313.withPackages (ps: with ps; [
      pyside6
      pyyaml
      pygobject3
      dbus-python
      gst-python
    ]))
  ];

  shellHook = ''
    export PYTHONPATH="$PWD/src:$PYTHONPATH"
    export GST_PLUGIN_PATH="${pkgs.gst_all_1.gst-plugins-base}/lib/gstreamer-1.0:${pkgs.gst_all_1.gst-plugins-good}/lib/gstreamer-1.0:${pkgs.pipewire}/lib/gstreamer-1.0:$GST_PLUGIN_PATH"
  '';
}
