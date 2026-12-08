::/*#! 2> /dev/null                                           #
@ 2>/dev/null # 2>nul & echo off & goto BOF                   #
if [ -f "$0.com" ] && [ "$0.com" -nt "$0" ]; then             #
  exec "$0.com" "$@"                                          #
fi                                                            #
rm -f "$0.com"                                                #
if [ -z ${SIREUM_HOME} ]; then                                #
  echo "Please set SIREUM_HOME env var"                       #
  exit -1                                                     #
fi                                                            #
exec ${SIREUM_HOME}/bin/sireum slang run "$0" "$@"         #
:BOF
if not defined SIREUM_HOME (
  echo Please set SIREUM_HOME env var
  exit /B -1
)
%SIREUM_HOME%\bin\sireum.bat slang run "%0" %*
exit /B %errorlevel%
::!#*/
// #Sireum

// Regenerates, builds, runs and checks every project, then reports (and, in the
// CI workflow that owns repository updates, pushes) what changed.  Modeled on
// hamr-tutorials' bin/build.cmd.
//
// For each project:
//   1. its sysmlv2/aadl-lib is refreshed from SYSML_AADL_LIBRARIES, when set;
//   2. bin/validate_isolette.py --regen regenerates the colcon workspace from the
//      model with HAMR, fails if that changed the user code, builds it, launches
//      it on its own ROS domain (DDS discovery limited to this machine), and
//      checks a 5-minute run with bin/check_isolette.py;
//   3. zips/<project>.zip is rebuilt.
//
// Then 'git status -s' shows what regeneration changed: new codegen output that
// passed every check.  In CI, the workflow that supplies branch_name commits it
// to that branch and pushes it; the updater job rebases it onto main.
//
// Usage: bin/build.cmd [zip-only]
//   zip-only: only rebuild the zips, from the projects as they are (no
//   regeneration, build or run), for example after editing a project by hand.
//
// Needs Linux, SIREUM_HOME (for 7zz) and git; without zip-only also ROS 2 Jazzy in
// /opt/ros/jazzy and python3.

import org.sireum._
import Helper._

val homeBin: Os.Path = Os.slashDir
val home: Os.Path = homeBin.up
val zipDir: Os.Path = home / "zips"
val zipTool: Os.Path = Os.path(Os.env("SIREUM_HOME").get) / "bin" / "7zz"
val zipOnly: B = ops.ISZOps(Os.cliArgs).contains("zip-only")

val projects = ISZ[String](
  "HAMR-SysMLv2-ROS2-Cpp-P-DP-Example",
  "HAMR-SysMLv2-ROS2-Cpp-P-DP-Simple-Isolette-add-DT-solution"
)

if (!Os.isLinux) {
  println("The ROS 2 projects are built and run on Linux only")
  Os.exit(0)
}

if (!zipOnly) {
  var failed = ISZ[String]()
  for (p <- projects) {
    if (!buildRos2Project(home / p, homeBin / "validate_isolette.py")) {
      failed = failed :+ p
    }
  }
  if (failed.nonEmpty) {
    eprintln(st"Failed: ${(failed, ", ")}".render)
    Os.exit(1)
  }
}

// The archives are rebuilt on every run, but one whose contents did not change is
// restored: 7z records each entry's modification time, and a checkout gives every
// file a fresh one, so an archive rebuilt from unchanged sources differs
// byte-for-byte and would otherwise be committed on every run.  Contents are
// compared by the per-entry path/size/CRC listing, which those times do not enter.
println("Rezipping the projects")
for (p <- projects) {
  val zipFile = zipDir / s"$p.zip"
  val before = zipContents(zipFile, zipTool)
  if (!zipit(home, p, zipFile, zipTool)) {
    eprintln(s"$p failed during zip")
    Os.exit(1)
  }
  if (before.nonEmpty && before == zipContents(zipFile, zipTool)) {
    // Identical contents: restore the committed archive.  One that is not in the last
    // commit has nothing to restore from, and is left as built.
    if (proc"git cat-file -e HEAD:zips/$p.zip".at(home).run().ok) {
      proc"git checkout HEAD -- $zipFile".at(home).runCheck()
    }
  } else {
    println(s"  contents of $p.zip changed")
  }
}
println()

val results = proc"git status -s".at(home).run()
if (results.out.size != 0) {
  // Something changed since the last codegen.  The changes are accepted, since
  // the regenerated projects kept their user code, built, and passed their runs.
  println("Detected the following changes:")
  println(results.out)
  println()

  // Only the caller that supplies branch_name pushes the changes, so that two
  // workflows never race to push the same branch (see .github/workflows).
  val branchOpt = Os.env("branch_name")
  if (isCI() && branchOpt.nonEmpty) {
    val branch = branchOpt.get
    proc"git checkout -b $branch".at(home).runCheck()
    proc"git add $home".at(home).runCheck()
    Os.proc(ISZ[String]("git", "commit", "-m", "GITHUB ACTIONS: Updating repo due to change detection.  See commit diff for more info")).at(home).runCheck()
    proc"git push --set-upstream origin $branch".at(home).runCheck()
  } else if (isCI()) {
    println("Changes were detected, but branch_name is not set, so they are not pushed")
  } else {
    println("Changes were detected.  Review, commit and push them yourself, since this isn't a CI run")
  }
} else {
  println("No changes detected")
}


object Helper {

  /** Zip project p of the repository at home into zipFile, with the project folder
    * at the top of the archive.  It holds the files git tracks plus the new ones
    * that are not ignored (codegen output added since the last commit), so the
    * build outputs, run logs and editor files the .gitignore lists stay out.
    */
  def zipit(home: Os.Path, p: String, zipFile: Os.Path, zipTool: Os.Path): B = {
    println(s"Zipping $p")
    val ls = proc"git ls-files --cached --others --exclude-standard -- $p".at(home).run()
    if (!ls.ok) {
      cprintln(T, ls.err)
      return F
    }
    var files = ISZ[String]()
    for (f <- ops.StringOps(ls.out).split(c => c == '\n') if f.size > 0 && (home / f).isFile) {
      files = files :+ f
    }
    val listFile = Os.temp()
    listFile.writeOver(st"${(files, "\n")}".render)
    zipFile.up.mkdirAll()
    zipFile.removeAll()
    val results = proc"$zipTool a -tzip $zipFile @$listFile".at(home).run()
    listFile.removeAll()
    if (!results.ok) {
      cprintln(F, results.out)
      cprintln(T, results.err)
      return F
    }
    return T
  }

  /** The archive's contents, as the per-entry path/size/CRC listing 7z reports, or
    * None() when the archive does not exist or cannot be read.  Not a hash of the
    * file: 7z stores each entry's modification time, which differs between
    * checkouts.
    */
  def zipContents(zipFile: Os.Path, zipTool: Os.Path): Option[String] = {
    if (!zipFile.exists) {
      return None()
    }
    val r = proc"$zipTool l -slt $zipFile".run()
    if (!r.ok) {
      return None()
    }
    var entries = ISZ[String]()
    var inEntries = F
    for (line <- ops.StringOps(r.out).split(c => c == '\n')) {
      val l = ops.StringOps(line).trim
      if (l == "----------") {
        // everything before this describes the archive itself, including its own
        // path, which differs between a checked-in zip and a rebuilt one
        inEntries = T
      } else if (inEntries) {
        val lo = ops.StringOps(l)
        if (lo.startsWith("Path = ") || lo.startsWith("Size = ") || lo.startsWith("CRC = ")) {
          entries = entries :+ l
        }
      }
    }
    return Some(st"${(entries, "\n")}".render)
  }

  def isCI(): B = {
    return Os.env("GITLAB_CI").nonEmpty || Os.env("GITHUB_ACTIONS").nonEmpty || Os.env("BUILD_ID").nonEmpty
  }

  // Replace the project's aadl-lib with the libraries in SYSML_AADL_LIBRARIES, when
  // that is set, so that CI picks up library updates as changes.
  def refreshAadlLib(root: Os.Path): Unit = {
    Os.env("SYSML_AADL_LIBRARIES") match {
      case Some(s) =>
        val aadlLibsDir = root / "sysmlv2" / "aadl-lib"
        aadlLibsDir.removeAll()
        Os.path(s).copyOverTo(aadlLibsDir)
        (aadlLibsDir / ".git").removeAll()
        (aadlLibsDir / ".gitattributes").removeAll()
        (aadlLibsDir / ".gitignore").removeAll()
      case _ =>
        println("SYSML_AADL_LIBRARIES is not set: keeping the project's aadl-lib")
    }
  }

  // validate is passed in: script-level vals are not in scope inside this object
  def buildRos2Project(root: Os.Path, validate: Os.Path): B = {
    println(s"Processing $root")
    refreshAadlLib(root)

    val ws = root / "hamr" / "ros"
    for (d <- ISZ("build", "install", "log")) {
      (ws / d).removeAll()
    }

    val r = proc"python3 $validate --regen $ws".at(root).console.echo.run()
    if (r.ok) {
      println(s"$root passed")
    } else {
      eprintln(s"$root failed (exit code ${r.exitCode}): see the output above")
    }
    println()

    // The workspace's build outputs are gitignored; removing them keeps the runner's disk
    // free.  log/ stays: it holds the run's log, which CI uploads
    for (d <- ISZ("build", "install")) {
      (ws / d).removeAll()
    }
    return r.ok
  }
}
