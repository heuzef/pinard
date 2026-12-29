# Run with nix-shell
let
  pkgs = import <nixpkgs> {};
in
pkgs.mkShell {
  packages = [
    # Même version mineure de Python que la production (Ubuntu 24.04)
    (pkgs.python312.withPackages (ps: with ps; [
      pip
      ## requirements.txt here : ##
      django_5_2 # Django 5.2 LTS
      gunicorn
      weasyprint
      pillow
      python-dotenv
      #############################
    ]))
    pkgs.sqlite # Client sqlite3 pour inspecter la base
  ];

  # Polices utilisées par WeasyPrint pour le PDF (équivalent de fonts-dejavu-core)
  FONTCONFIG_FILE = pkgs.makeFontsConf { fontDirectories = [ pkgs.dejavu_fonts ]; };

  shellHook = ''
    export LD_LIBRARY_PATH="${pkgs.stdenv.cc.cc.lib.outPath}/lib:${pkgs.pythonManylinuxPackages.manylinux2014Package}/lib:$LD_LIBRARY_PATH";
    echo "Environnement prêt ! Pour démarrer le serveur : python manage.py runserver"
  '';
}
