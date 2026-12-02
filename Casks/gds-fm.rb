cask "gds-fm" do
  version "0.2.8"
  sha256 "31a25bdd72f162b62f1a5d5e25b346345722b4c81787a51960c987a49b691aca"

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
