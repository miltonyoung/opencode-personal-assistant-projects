(*
  Auto-tag party for Sunday Album tethered captures.
  Reads booth configuration from ~/.sunday_album/config.json and then reads
  active_party.txt from the SMB share. Tags the most recently added variant
  with a party keyword. Falls back to party-unassigned if none active.
*)

use AppleScript version "2.4"
use scripting additions

property configPath : (POSIX path of (path to home folder as string)) & ".sunday_album/config.json"
property fallbackParty : "unassigned"

on CO_CaptureDone(rawFilePath)
	set {boothID, partyFile} to loadBoothConfig()
	set partyID to readActiveParty(partyFile)
	
	tell application "Capture One"
		tell front document
			-- Capture One fires CO_CaptureDone immediately; the new variant is usually
			-- the last one in the collection or the current selection. Try selection first,
			-- then fall back to the last variant.
			set targetVariants to {}
			try
				set targetVariants to selected variants
			end try
			
			if (count of targetVariants) is 0 then
				set allVariants to variants
				set variantCount to count of allVariants
				if variantCount > 0 then
					set targetVariants to {item variantCount of allVariants}
				end if
			end if
			
			if (count of targetVariants) is 0 then
				display notification "Could not find a variant to tag for " & rawFilePath with title "Sunday Album Party Tag"
				return
			end if
			
			repeat with v in targetVariants
				tell v to make keyword with properties {name:"party-" & partyID}
			end repeat
			display notification "Tagged " & (count of targetVariants) & " variant(s) with party-" & partyID with title "Sunday Album Party Tag"
		end tell
	end tell
end CO_CaptureDone

on loadBoothConfig()
	try
		set boothID to do shell script "jq -r '.booth_id' " & quoted form of configPath
	on error
		set boothID to "booth-1"
	end try
	try
		set shareRoot to do shell script "jq -r '.active_party_share_root' " & quoted form of configPath
	on error
		set shareRoot to "/Users/sundayalbum/sunday_album/booth"
	end try
	return {boothID, shareRoot & "/" & boothID & "/active_party.txt"}
end loadBoothConfig

on readActiveParty(partyFile)
	try
		set fileText to do shell script "cat " & quoted form of partyFile & " 2>/dev/null || true"
		set cleanText to do shell script "echo " & quoted form of fileText & " | sed 's/^[[:space:]]*//;s/[[:space:]]*$//' | grep -v '^$' | head -n 1"
		if cleanText is "" then
			return fallbackParty
		end if
		return cleanText
	on error
		return fallbackParty
	end try
end readActiveParty
