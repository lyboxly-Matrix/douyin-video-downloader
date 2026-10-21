# Third-party notices

Playwright for Python 1.60.0 and its bundled Node.js driver are included for the owned-browser capture session. Playwright uses Apache-2.0; upstream license/notice files and driver third-party notices are included in licenses/. Installed Microsoft Edge or Google Chrome is launched separately and is not redistributed with this application. The implementation uses the public Playwright network APIs; MediaGo was consulted as an architectural reference, and its source code was not copied.

This application dynamically uses unmodified PySide6 / Shiboken6 / Qt 6.11.1 under the applicable LGPLv3 terms. Included modules are Qt Core, GUI, Widgets and their Windows platform plugins. License texts are distributed in the licenses directory. Qt source and license information: https://download.qt.io/archive/qt/6.11/6.11.1/ and https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v6.11.1 . Users may rebuild this application from the provided Python source with compatible modified Qt/PySide libraries. PyInstaller bundles those shared libraries; source and build instructions are included to enable rebuilding/replacement. No proprietary license is asserted over third-party libraries.

Requests (Apache 2.0), urllib3 (MIT), charset-normalizer (MIT), idna (BSD), certifi (MPL 2.0), Brotli (MIT), and Python (PSF license) retain their respective copyrights and licenses. Exact installed versions and upstream license files are in licenses/. PyInstaller is a build dependency with its bootloader distribution exception; its license is included.

Application source and the shared read-only cache accessor are developed for this user's tools. No third-party video content, browser cookies or cached user data are included in the release or source archive.
