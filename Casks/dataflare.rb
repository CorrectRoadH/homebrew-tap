cask "dataflare" do
  arch arm: "aarch64", intel: "x64"

  version "3.2.6"
  sha256 arm:   "81f304b414cccf2e8b3aff734ff1dfdfc754a335d47e619d2d18dc20a90aca16",
         intel: "a09c1c0b6ddd91ff49516cd99646187cf9177388510f4e2dfab29bd79f3d67a8"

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
