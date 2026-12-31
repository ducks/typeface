{
  description = "Typeface development shell";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  outputs = { nixpkgs, ... }: {
    devShells = nixpkgs.lib.genAttrs [ "x86_64-linux" "aarch64-linux" "aarch64-darwin" "x86_64-darwin" ] (system:
      let pkgs = nixpkgs.legacyPackages.${system};
      in { default = pkgs.mkShell {
        packages = with pkgs; [ cargo rustc rustfmt clippy gnumake nodejs ruff harfbuzz opentype-sanitizer
          (python3.withPackages (p: [ p.fonttools p.uharfbuzz p.cryptography p.jsonschema p.cbor2 p.msgpack ])) ];
      }; });
  };
}
