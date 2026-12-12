# Third-party libraries

**MUD4all is licensed under the GNU GPL version 3 or later** (see [LICENSE](LICENSE) and
[EXCEPTION.md](EXCEPTION.md)). The licenses below apply **only to the libraries made by other people** that
MUD4all uses and that its installers carry. Each library keeps its own license.

## Libraries

| Library | Used for | License | Copyright |
| --- | --- | --- | --- |
| [Python](https://www.python.org/) | Running the program | PSF License | Python Software Foundation |
| [wxPython](https://wxpython.org/) and wxWidgets | Windows and controls | wxWindows Library Licence (LGPL with exception) | Julian Smart, Robert Roebling and others |
| [accessible_output3](https://pypi.org/project/accessible-output3/) | Speech through screen readers | MIT | 2023 Luna R |
| [libloader](https://pypi.org/project/libloader/) | Used by accessible_output3 | MIT | 2019 Christopher Toth |
| [platform_utils](https://pypi.org/project/platform_utils/) | Used by accessible_output3 | MIT | 2019 Christopher Toth |
| [pyminiaudio](https://github.com/irmen/pyminiaudio) | Sounds | MIT | 2019 Irmen de Jong; miniaudio: David Reid; stb_vorbis: Sean Barrett |
| [cffi](https://cffi.readthedocs.io/) | Used by pyminiaudio | MIT-0 | cffi authors |
| [pycparser](https://github.com/eliben/pycparser) | Used by cffi | BSD 3-Clause | Eli Bendersky |
| [PyObjC](https://github.com/ronaldoussoren/pyobjc) (macOS) | System voice | MIT | Bill Bumgarner, Ronald Oussoren and others |
| [appscript](https://appscript.sourceforge.io/) (macOS) | VoiceOver | Public domain | appscript authors |
| [PyInstaller](https://pyinstaller.org/) bootloader | Starting the Windows and macOS programs | GPL 2 with an exception for bundled programs | PyInstaller Development Team |

The Linux AppImage also carries Python, wxWidgets, the speech-dispatcher Python client (`speechd`, LGPL 2.1 or
later, Brailcom) and shared libraries from Ubuntu 20.04, each under its own license. GTK, GLib and the desktop
libraries are used from the player's system.

## Screen reader libraries

The Windows installers include the libraries below, as shipped with accessible_output3, so that MUD4all can talk
to screen readers. They belong to their owners. **The proprietary ones are not covered by MUD4all's license**;
[EXCEPTION.md](EXCEPTION.md) is what allows distributing them together with MUD4all.

| File | Screen reader | License |
| --- | --- | --- |
| `nvdaControllerClient32.dll`, `nvdaControllerClient64.dll` | [NVDA](https://www.nvaccess.org/) | LGPL 2.1, NV Access and contributors |
| `SAAPI32.dll` | System Access | Proprietary, Serotek |
| `dolapi.dll` | Dolphin (SuperNova) | Proprietary, Dolphin Computer Access |
| `PCTKUSR.dll`, `PCTKUSR64.dll` | PC-Talker | Proprietary, its developer |
| `ZDSRAPI.dll`, `ZDSRAPI_x64.dll` | ZDSR | Proprietary, its developer |

JAWS, VoiceOver, Orca, SAPI and speech-dispatcher are used through what is already installed on the computer;
MUD4all does not distribute them.

All product names are trademarks of their owners. Their use here does not mean they endorse MUD4all.

## License texts of the permissive libraries

### MIT (accessible_output3, libloader, platform_utils, pyminiaudio, PyObjC)

> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
> documentation files (the "Software"), to deal in the Software without restriction, including without limitation
> the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and
> to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of
> the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO
> THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
> AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF
> CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
> DEALINGS IN THE SOFTWARE.

### BSD 3-Clause (pycparser)

> Redistribution and use in source and binary forms, with or without modification, are permitted provided that the
> following conditions are met:
>
> 1. Redistributions of source code must retain the above copyright notice, this list of conditions and the
>    following disclaimer.
> 2. Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the
>    following disclaimer in the documentation and/or other materials provided with the distribution.
> 3. Neither the name of the copyright holder nor the names of its contributors may be used to endorse or promote
>    products derived from this software without specific prior written permission.
>
> THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED
> WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A
> PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY
> DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO,
> PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
> CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR
> OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
