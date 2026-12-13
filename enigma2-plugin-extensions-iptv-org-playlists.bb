SUMMARY = "Make IPTV bouquets based on m3u playlists from github.com/iptv-org"
MAINTAINER = "Lululla"
SECTION = "base"
PRIORITY = "required"
LICENSE = "proprietary"

require conf/license/license-gplv2.inc

RDEPENDS:${PN} = "python3-requests"

inherit allarch gitpkgv

SRCREV = "${AUTOREV}"
PV = "1.2.0+git${SRCPV}"
PKGV = "1.2.0+git${GITPKGV}"
VER = "1.2.0"
PR = "r0"

SRC_URI = "git://github.com/Belfagor2005/iptv-org-playlists.git;protocol=https;branch=main"

S = "${WORKDIR}/git"

FILES:${PN} = "/usr/*"

do_install() {
    cp -af --no-preserve=ownership ${S}/usr* ${D}/
}
