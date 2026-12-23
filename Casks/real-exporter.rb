cask "real-exporter" do
  version "0.3.0"
  sha256 "4a369cadaf06bab09b1d30f6bff1529c6fd79c91edc5bd035801192fcdf19375"

  url "https://github.com/jorisnoo/RealExporter/releases/download/#{version}/RealExporter-#{version}.dmg"
  name "RealExporter"
  desc "Export and convert BeReal data"
  homepage "https://github.com/jorisnoo/RealExporter"

  auto_updates true
  depends_on macos: :sonoma

  app "RealExporter.app"

  zap trash: [
    "~/Library/Caches/ch.noordermeer.RealExporter",
    "~/Library/HTTPStorages/ch.noordermeer.RealExporter",
    "~/Library/Preferences/ch.noordermeer.RealExporter.plist",
  ]
end
