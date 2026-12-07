cask "herdr-app" do
  version "0.1.20"
  sha256 "de7347a1ad8b65dbdf2892108ccf1867072619fbe74fd31d885d221a824cb5e2"

  url "https://github.com/CorrectRoadH/herdr-app/releases/download/v#{version}/herdr-app-macos-x86_64.tar.gz"
  name "Herdr"
  desc "Desktop app for the Herdr terminal workspace"
  homepage "https://github.com/CorrectRoadH/herdr-app"

  livecheck do
    url :url
    strategy :github_latest
  end

  auto_updates true
  depends_on arch: :x86_64
  # The executable declares macOS 10.12, below Homebrew's minimum.
  depends_on :macos

  app "Herdr.app"
  binary "#{appdir}/Herdr.app/Contents/MacOS/Herdr", target: "herdr-app"

  postflight_steps do
    run "/usr/bin/xattr", args: ["-dr", "com.apple.quarantine", "{{appdir}}/Herdr.app"]
  end

  zap trash: "~/.config/herdr-app"

  caveats <<~EOS
    This Intel build is ad hoc signed and has not been notarized by Apple.
  EOS
end
