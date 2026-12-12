cask "dataflare" do
  arch arm: "aarch64", intel: "x64"

  version "3.2.6"
  sha256 arm:   "6a7b1f58c992e9a2250502a7b0218959b658ccf02df59237cb5edf313f8c6bb8",
         intel: "a64365e22e232214d97e177ba35aa15b3044e35bb2feca2471b23464d7b643ee"

  url "https://github.com/CorrectRoadH/dataflare/releases/download/v#{version}/Dataflare_#{version}_#{arch}.dmg"
  name "Dataflare"
  desc "Desktop database manager"
  homepage "https://github.com/CorrectRoadH/dataflare"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on :macos

  app "Dataflare.app"

  postflight_steps do
    run "/usr/bin/xattr", args: ["-dr", "com.apple.quarantine", "{{appdir}}/Dataflare.app"]
  end

  zap trash: [
    "~/Library/Application Support/app.dataflare.desktop",
    "~/Library/Caches/app.dataflare.desktop",
    "~/Library/Preferences/app.dataflare.desktop.plist",
    "~/Library/Saved Application State/app.dataflare.desktop.savedState",
  ]

  caveats <<~EOS
    This build is ad hoc signed and has not been notarized by Apple.
    In-app updates are disabled; upgrade via `brew upgrade --cask dataflare`.
  EOS
end
