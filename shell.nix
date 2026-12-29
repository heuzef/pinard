# Run with nix-shell
let
  pkgs = import <nixpkgs> {};
in
pkgs.mkShell {
  packages = [
    (pkgs.python313.withPackages (ps: with ps; [
      pip
      ## requirements.txt here : ##
      django_5_2 # Django 5.2 LTS
      gunicorn
      weasyprint
      pillow
      python-dotenv
      #############################
    ]))
  ];

  shellHook = ''
    export LD_LIBRARY_PATH="${pkgs.stdenv.cc.cc.lib.outPath}/lib:${pkgs.pythonManylinuxPackages.manylinux2014Package}/lib:$LD_LIBRARY_PATH";
    echo "Environnement prêt ! Pour démarrer le serveur : django-admin runserver"
  '';
}
