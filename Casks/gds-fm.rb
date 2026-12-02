cask "gds-fm" do
  version "0.2.9"
  sha256 "254efe385cd9279194601eec66bf8f5f05452de1e61595322f21b70671b64af1"

  url "https://github.com/jorisnoo/GDSPlayer/releases/download/#{version}/GDS.FM-#{version}.dmg"
  name "GDS.FM"
  desc "Menu bar player for GDS.FM radio"
  homepage "https://github.com/jorisnoo/GDSPlayer"

  auto_updates true
  depends_on macos: :sequoia

  app "GDS.FM.app"

  zap trash: [
    "~/Library/Caches/ch.noordermeer.GDSPlayer",
    "~/Library/HTTPStorages/ch.noordermeer.GDSPlayer",
    "~/Library/Preferences/ch.noordermeer.GDSPlayer.plist",
  ]
end
