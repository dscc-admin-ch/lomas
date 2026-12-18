{
  pkgs,
  lib,
  config,
  ...
}:

let
  cfg = config.lomas;

  inherit (builtins) genList;

  inherit (lib)
    types
    mkIf
    mkMerge
    mkOption
    mkEnableOption
    genAttrs
    ;

  inherit
    (import ./utils.nix {
      inherit lib;
      inherit (config.git) root;
    })
    wrapScript
    ;

  clientIdSecret = types.submodule {
    options.client_id = mkOption {
      type = types.str;
    };
    options.client_secret = mkOption {
      type = types.str;
    };
    options.redirect_uri = mkOption {
      default = null;
      type = types.nullOr types.str;
    };
  };

  notifyRoot = "${config.devenv.runtime}/processes/notify";
in
{
  options.lomas = {
    enable = mkEnableOption "Enable Lomas Itself";

    reload = mkOption {
      type = types.bool;
      default = true;
      description = "Reload server and worker on filechange if set to true.";
    };

    serverHostAddr = mkOption {
      type = types.str;
      default = "localhost";
      example = "lomas-server.domain";
      description = "Lomas Server address";
    };

    serverBindIp = mkOption {
      type = types.str;
      default = "localhost";
      example = "0.0.0.0";
      description = "Lomas Server bind ip";
    };

    baseUrl = mkOption {
      type = types.str;
      default = "/";
      example = "/api, /api/v1, /";
      description = "Lomas Api base Url";
    };

    workerApiKey = mkOption {
      type = types.str;
      default = "workerdeadbeef";
      example = "supersecretworkerkey";
      description = "Api key for worker calls to server worker api.";
    };

    worker.replicas = mkOption {
      type = types.ints.positive;
      default = 2;
      description = "Number of Worker processes";
    };

    dashboard.host = mkOption {
      type = types.str;
      default = "localhost";
      example = "lomas-dashboard.domain";
      description = "Lomas Dashboard address";
    };

    dashboard.baseUrl = mkOption {
      type = types.str;
      default = "/admin";
      example = "\"\" /admin /dashboard";
      description = "Lomas Dashboard Base Url";
    };

    oidc.enable = mkEnableOption "Enable OIDC for lomas";

    oidc.providerUrl = mkOption {
      type = types.str;
      description = "OIDC provider url.";
    };

    oidc.discoveryUrl = mkOption {
      type = types.str;
      default = "${cfg.oidc.providerUrl}/.well-known/openid-configuration";
      description = "OIDC provider discovery url.";
    };

    # TODO better name for this?
    oidc.queryUserinfo = mkOption {
      type = types.bool;
      description = "Whether to query the userinfo endpoint or parse access tokens as jwts.";
    };

    oidc.clients.apiServer = mkOption {
      type = clientIdSecret;
      description = "OIDC client for api server";
    };

    oidc.clients.apiClient = mkOption {
      type = types.str;
      description = "OICD public client name for api client";
    };

    oidc.clients.adminDashboard = mkOption {
      type = clientIdSecret;
      description = "OIDC client for admin dashboard";
    };

    oidc.clients.grafanaDashboard = mkOption {
      type = clientIdSecret;
      description = "OIDC client for grafana dashboard";
    };

    client.marimo.password = mkOption {
      type = types.nullOr types.str;
      description = "Password of the marimo editor for the client notebooks (no password if null)";
    };

  };

  config = mkIf cfg.enable (mkMerge [
    {
      ##########
      # WORKER #
      ##########
      processes =
        let
          procNames = genList (i: "worker-${toString i}") cfg.worker.replicas;
        in
        genAttrs procNames (name: {
          exec = ''
            mkdir -p ${notifyRoot}
            ${lib.getExe pkgs.socat} -t3 -u UNIX-RECV:$NOTIFY_SOCKET,unlink-early OPEN:${notifyRoot}/${name}.log,creat,trunc &
            exec lomas work
          '';
          cwd = "${config.git.root}/server/lomas_server";
          env.NOTIFY_SOCKET = "${notifyRoot}/${name}.sock";
          ready.exec = "${pkgs.ripgrep}/bin/rg -q 'READY=1' ${notifyRoot}/${name}.log";
        });
    }

    {
      processes.lomas-server = {
        exec = ''
          mkdir -p ${notifyRoot}
          ${lib.getExe pkgs.socat} -t3 -u UNIX-RECV:$NOTIFY_SOCKET,unlink-early OPEN:${notifyRoot}/lomas.log,creat,trunc &
          exec lomas start
        '';
        cwd = "${config.git.root}/server/lomas_server";
        env.NOTIFY_SOCKET = "${notifyRoot}/lomas.sock";
        ready = {
          exec = "${pkgs.ripgrep}/bin/rg -q 'READY=1' ${notifyRoot}/lomas.log";
          # mutually exclusive probes in process-compose
          http.get = mkIf false {
            inherit (cfg) host;
            port = lib.toInt config.ports.lomas.adminApiService;
            path = "/live";
          };
          failure_threshold = if (config.env.LOMAS_SERVER_reload == "true") then 100 else 3;
        };
      };

      #############
      # DASHBOARD #
      #############

      env = {
        STREAMLIT_SERVER_PORT = config.ports.streamlit;
        STREAMLIT_SERVER_BASE_URL_PATH = cfg.dashboard.baseUrl;
        STREAMLIT_SERVER_HEADLESS = true;
        STREAMLIT_BROWSER_GATHER_USAGE_STATS = 0;
      };

      processes.admin-dashboard =
        let
          inherit (cfg.oidc.clients.adminDashboard) client_id client_secret redirect_uri;
          secretFile = pkgs.writeText "secrets.toml" ''
            [auth]
            client_id = "${client_id}"
            client_secret = "${client_secret}"
            redirect_uri = "${redirect_uri}"
            server_metadata_url = "${cfg.oidc.discoveryUrl}"
            cookie_secret = "changeme"
            expose_tokens = [ "access", "id" ]
          '';
        in
        {
          exec = ''
            exec streamlit run lomas_server/administration/dashboard/about.py
          '';
          cwd = "${config.git.root}/server";
          env = builtins.mapAttrs (_name: toString) {
            STREAMLIT_SECRETS_FILES = secretFile;
          };
          ready.http.get = {
            inherit (cfg.dashboard) host;
            port = lib.toInt config.ports.streamlit;
            path = "${cfg.dashboard.baseUrl}/ping";
          };
        };

      scripts.run-marimo =
        let
          args = [
            "--host 0.0.0.0"
            "--port ${config.ports.marimo}"
            "--headless"
            (
              if cfg.client.marimo.password == null then
                "--no-token"
              else
                "--token-password-file ${pkgs.writeText "marimoPassword" cfg.client.marimo.password}"
            )
          ];
        in
        wrapScript {
          pwd = "client/notebooks/marimo";
          exec = "marimo edit ${builtins.concatStringsSep " " args}";
        };
    }
  ]);
}
