// AltBrowse (3 Dec 2026): the two icon styles. See altbrowse_icon_style.h.

#include "chrome/browser/win/altbrowse_icon_style.h"

#include <windows.h>

#include <shlobj.h>

#include <atomic>

#include "base/base_paths.h"
#include "base/base_paths_win.h"
#include "base/files/file_enumerator.h"
#include "base/files/file_path.h"
#include "base/functional/bind.h"
#include "base/logging.h"
#include "base/path_service.h"
#include "base/task/single_thread_task_runner.h"
#include "base/task/thread_pool.h"
#include "base/win/shortcut.h"
#include "chrome/app/altbrowse_icon_resources.h"
#include "chrome/browser/browser_process.h"
#include "chrome/browser/profiles/profile_attributes_storage.h"
#include "chrome/browser/profiles/profile_manager.h"
#include "chrome/install_static/install_details.h"
#include "chrome/install_static/install_util.h"
#include "components/prefs/pref_registry_simple.h"
#include "components/prefs/pref_service.h"

namespace altbrowse {

namespace {

// The style last written to the taskbar pins (-1: never). Pins are only rewritten when the window
// style differs from this, so an icon a user picked by hand (Properties > Change Icon) is left alone
// until the setting itself changes.
constexpr char kPinsAppliedPref[] = "browsecraft.icon_style.pins_applied";

std::atomic<int> g_window_style{kIconStyleClassic};

int Normalise(int style) {
  return style == kIconStyleBold ? kIconStyleBold : kIconStyleClassic;
}

// Points every shortcut in `dir` whose target is `exe` at `exe`,`index`, if its icon is AltBrowse's
// own (none = the exe's first icon, the exe itself, or a profile's "Google Profile.ico").
void UpdateDir(const base::FilePath& dir,
               bool recursive,
               const base::FilePath& exe,
               int index) {
  if (dir.empty()) {
    return;
  }
  base::FileEnumerator files(dir, recursive, base::FileEnumerator::FILES,
                             FILE_PATH_LITERAL("*.lnk"));
  for (base::FilePath lnk = files.Next(); !lnk.empty(); lnk = files.Next()) {
    base::win::ShortcutProperties now;
    if (!base::win::ResolveShortcutProperties(
            lnk,
            base::win::ShortcutProperties::PROPERTIES_TARGET |
                base::win::ShortcutProperties::PROPERTIES_ICON,
            &now) ||
        !base::FilePath::CompareEqualIgnoreCase(now.target.value(),
                                                exe.value())) {
      continue;
    }
    const bool icon_is_exe =
        now.icon.empty() ||
        base::FilePath::CompareEqualIgnoreCase(now.icon.value(), exe.value());
    const bool icon_is_profile =
        !now.icon.empty() &&
        base::FilePath::CompareEqualIgnoreCase(now.icon.BaseName().value(),
                                               L"Google Profile.ico");
    if (!icon_is_exe && !icon_is_profile) {
      continue;  // someone else's icon: leave it
    }
    if (icon_is_exe && (now.icon.empty() ? 0 : now.icon_index) == index) {
      continue;  // already right
    }
    base::win::ShortcutProperties update;
    update.set_icon(exe, index);
    if (base::win::CreateOrUpdateShortcutLink(
            lnk, update, base::win::ShortcutOperation::kUpdateExisting)) {
      SHChangeNotify(SHCNE_UPDATEITEM, SHCNF_PATH, lnk.value().c_str(),
                     nullptr);
      LOG(WARNING) << "AltBrowse icon style: " << lnk << " -> icon " << index;
    } else {
      LOG(WARNING) << "AltBrowse icon style: could not change " << lnk
                   << " (no write access?)";
    }
  }
}

// On a COM thread: the user's taskbar pins (and the implicit ones Windows keeps for the jump list).
void UpdatePins(int index) {
  base::FilePath exe;
  if (!base::PathService::Get(base::FILE_EXE, &exe)) {
    return;
  }
  auto dir = [](int key) {
    base::FilePath path;
    base::PathService::Get(key, &path);
    return path;
  };
  UpdateDir(dir(base::DIR_TASKBAR_PINS), /*recursive=*/false, exe, index);
  UpdateDir(dir(base::DIR_IMPLICIT_APP_SHORTCUTS), /*recursive=*/true, exe,
            index);
}

}  // namespace

void RegisterIconStylePrefs(PrefRegistrySimple* registry) {
  registry->RegisterIntegerPref(kIconStyleWindowPref, kIconStyleClassic);
  registry->RegisterIntegerPref(kPinsAppliedPref, -1);
}

void LoadIconStyle(PrefService* local_state) {
  if (local_state) {
    g_window_style = Normalise(local_state->GetInteger(kIconStyleWindowPref));
  }
}

int WindowIconStyle() {
  return g_window_style;
}

int WindowIconResourceId() {
  return WindowIconStyle() == kIconStyleBold
             ? install_static::InstallDetails::Get().app_icon_resource_id()
             : IDR_ALTBROWSE_CLASSIC;
}

int ExeIconIndex(int style) {
  return style == kIconStyleBold ? install_static::GetAppIconResourceIndex()
                                 : ALTBROWSE_CLASSIC_EXE_ICON_INDEX;
}

int WindowExeIconIndex() {
  return ExeIconIndex(WindowIconStyle());
}

std::string WindowIconStyleSuffix() {
  return WindowIconStyle() == kIconStyleBold ? "-bold" : "-classic";
}

void StartPinIconUpdates(PrefService* local_state) {
  if (!local_state) {
    return;
  }
  ProfileManager* profile_manager = g_browser_process->profile_manager();
  if (!profile_manager ||
      profile_manager->GetProfileAttributesStorage().GetNumberOfProfiles() !=
          1u ||
      local_state->GetInteger(kPinsAppliedPref) == WindowIconStyle()) {
    return;
  }
  local_state->SetInteger(kPinsAppliedPref, WindowIconStyle());
  base::ThreadPool::CreateCOMSTATaskRunner(
      {base::MayBlock(), base::TaskPriority::BEST_EFFORT,
       base::TaskShutdownBehavior::CONTINUE_ON_SHUTDOWN})
      ->PostTask(FROM_HERE, base::BindOnce(&UpdatePins, WindowExeIconIndex()));
}

}  // namespace altbrowse
