(*
  Sunday Album manual export hotkey.
  Export all unexported variants in the current collection.
  Adds keyword "exported" and processes each variant using enabled recipes.
*)

use AppleScript version "2.4"
use scripting additions

tell application "Capture One"
	tell front document
		set currentVariants to variants of current collection
		set unexportedVariants to {}
		
		repeat with v in currentVariants
			set kwNames to {}
			repeat with kw in keywords of v
				set end of kwNames to name of kw
			end repeat
			
			if kwNames does not contain "exported" then
				set end of unexportedVariants to v
			end if
		end repeat
		
		set exportCount to count of unexportedVariants
		
		if exportCount is 0 then
			display notification "No unexported photos found." with title "Sunday Album Export"
			return
		end if
		
		repeat with v in unexportedVariants
			tell v to make keyword with properties {name:"exported"}
			-- Process the variant object directly instead of converting to a path.
			set batchID to process v
			if batchID starts with "ERROR" then
				display notification batchID with title "Sunday Album Export Error"
			end if
		end repeat
		
		display notification "Queued " & exportCount & " photo(s) for export." with title "Sunday Album Export"
	end tell
end tell
